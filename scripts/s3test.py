"""Quick S3 connectivity check: write a file, read it back, compare, clean up.

Configure with environment variables or a .env file:
    S3_ENDPOINT=""
    S3_BUCKET=""
    S3_ACCESS_KEY=""
    S3_SECRET_KEY=""
    S3_REGION=optional, default "local"
"""
import os
import sys
import time
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


def load_dotenv():
    """Read KEY=value lines from a .env file next to this script or in the current folder."""
    for folder in (Path.cwd(), Path(__file__).resolve().parent):
        env_file = folder / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
            return
def require(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Missing environment variable: {name}")
    return value


def main():
    load_dotenv()
    bucket = require("S3_BUCKET")
    s3 = boto3.client(
        "s3",
        region_name=os.environ.get("S3_REGION", "local"),
        endpoint_url=require("S3_ENDPOINT"),
        aws_access_key_id=require("S3_ACCESS_KEY"),
        aws_secret_access_key=require("S3_SECRET_KEY"),
        config=Config(s3={"addressing_style": "path"}, signature_version="s3v4"),
    )

    key = f"test-{int(time.time() * 1000)}.txt"
    content = "testtest"
    print("Starting S3 verification...\n")

    try:
        print(f"Phase 1: writing {key}...")
        s3.put_object(Bucket=bucket, Key=key, Body=content.encode("utf-8"), ContentType="text/plain")
        print("WRITE PASSED\n")
    except (ClientError, BotoCoreError) as error:
        sys.exit(f"WRITE FAILED: {error}")

    ok = False
    try:
        print(f"Phase 2: reading back {key}...")
        response = s3.get_object(Bucket=bucket, Key=key)
        try:
            data = response["Body"].read().decode("utf-8")
        finally:
            response["Body"].close()
        if data == content:
            print(f'READ PASSED: got "{data}"\n')
            ok = True
        else:
            print(f"READ MISMATCH: expected {content!r}, received {data!r}\n")
    except (ClientError, BotoCoreError) as error:
        print(f"READ FAILED: {error}\n")

    try:
        s3.delete_object(Bucket=bucket, Key=key)
        print("Cleanup: test file deleted.")
    except (ClientError, BotoCoreError) as error:
        print(f"Cleanup failed (delete {key} manually): {error}")

    print("SUCCESS: keys work with the S3 SDK." if ok else "FAILED: see messages above.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()