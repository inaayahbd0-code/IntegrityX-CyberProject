import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API_URL = os.environ.get("INTEGRITYX_URL", "https://integrityx-cyberproject.onrender.com")


def hash_file(path):
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(64 * 1024):
            sha.update(chunk)
    return sha.hexdigest()


def stop_on_error(error):
    # A folder that cannot be listed would otherwise look like its files were deleted
    sys.exit(f"Cannot read folder: {error}")


def read_folder(folder):
    files, unreadable = {}, []
    for root, _dirs, names in os.walk(folder, onerror=stop_on_error):
        for name in names:
            full = os.path.join(root, name)
            path = os.path.relpath(full, folder).replace(os.sep, "/")
            try:
                files[path] = hash_file(full)
            except OSError:
                unreadable.append(path)
    return files, unreadable


def send_scan(api_key, body):
    request = urllib.request.Request(
        f"{API_URL}/scans",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": api_key},
    )
    for attempt in range(1, 4):
        try:
            #sleeping free server takes a while to wake up
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500:
                sys.exit(f"Server rejected the scan ({error.code}): {error.read().decode()}")
            problem = error
        except OSError as error:
            problem = error
        print(f"Attempt {attempt} failed: {problem}")
        if attempt < 3:
            time.sleep(10)
    sys.exit("Could not reach the server.")


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("Usage: python agent.py <folder>")
    api_key = os.environ.get("INTEGRITYX_API_KEY")
    if not api_key:
        sys.exit("Set the INTEGRITYX_API_KEY environment variable first.")

    files, unreadable = read_folder(sys.argv[1])
    # the same scan_key is reused on retries, so no duplicate scans are stored
    body = {"scan_key": str(uuid.uuid4()), "files": files, "unreadable": unreadable}
    result = send_scan(api_key, body)

    print(f"Scan {result['scan_id']}: {len(files)} file(s) hashed")
    for change in result["changes"]:
        print(f"  [{change['change']}] {change['path']}")
    if not result["changes"]:
        print("  No changes from the baseline.")


if __name__ == "__main__":
    main()
