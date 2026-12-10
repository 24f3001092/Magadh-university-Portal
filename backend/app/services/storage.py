"""Storage backends for private documents.

Documents are never served from a public path: access goes through an
authenticated, permission-checked API endpoint. STORAGE_BACKEND selects the
backend; `local` writes to UPLOAD_DIR, `s3` writes to an S3-compatible
bucket (MinIO/AWS) using boto3.
"""
import os

from flask import current_app


class LocalStorage:
    name = "local"

    def save(self, stream, stored_name: str) -> dict:
        from .documents import upload_dir

        path = os.path.join(upload_dir(), stored_name)
        with open(path, "wb") as fh:
            fh.write(stream.read())
        return {"backend": self.name, "key": stored_name}

    def open(self, key: str):
        from .documents import upload_dir

        return open(os.path.join(upload_dir(), key), "rb")

    def delete(self, key: str) -> None:
        from .documents import upload_dir

        path = os.path.join(upload_dir(), key)
        if os.path.exists(path):
            os.remove(path)


class S3Storage:
    name = "s3"

    def _client(self):
        import boto3

        return boto3.client(
            "s3",
            endpoint_url=current_app.config.get("S3_ENDPOINT_URL"),
            aws_access_key_id=current_app.config.get("S3_ACCESS_KEY"),
            aws_secret_access_key=current_app.config.get("S3_SECRET_KEY"),
            region_name=current_app.config.get("S3_REGION", "us-east-1"),
        )

    def save(self, stream, stored_name: str) -> dict:
        key = f"documents/{stored_name}"
        self._client().upload_fileobj(
            stream, current_app.config["S3_BUCKET"], key,
            ExtraArgs={"ContentType": "application/octet-stream",
                       "ServerSideEncryption": "AES256"},
        )
        return {"backend": self.name, "key": key}

    def open(self, key: str):
        import io

        obj = self._client().get_object(Bucket=current_app.config["S3_BUCKET"], Key=key)
        return io.BytesIO(obj["Body"].read())

    def delete(self, key: str) -> None:
        self._client().delete_object(Bucket=current_app.config["S3_BUCKET"], Key=key)


def get_storage():
    backend = current_app.config.get("STORAGE_BACKEND", "local")
    if backend == "s3":
        return S3Storage()
    return LocalStorage()
