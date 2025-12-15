import io
import os
import tempfile
from dataclasses import dataclass
from typing import List, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


# Only drive file read scope is needed for this demo.
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


@dataclass
class DriveFile:
    id: str
    name: str
    mime_type: str


class DriveClient:
    """Lightweight Google Drive client for listing and downloading files."""

    def __init__(
        self,
        credentials_path: str = "credentials.json",
        token_path: str = "token.json",
    ) -> None:
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.creds = self._authorize()
        self.service = build("drive", "v3", credentials=self.creds)

    def _authorize(self) -> Credentials:
        creds: Credentials | None = None
        if os.path.exists(self.token_path):
            creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
            with open(self.token_path, "w", encoding="utf-8") as token:
                token.write(creds.to_json())
        return creds

    def list_supported_files(self, folder_id: str) -> List[DriveFile]:
        query = (
            f"'{folder_id}' in parents and trashed = false "
            "and (mimeType='application/pdf' "
            "or mimeType='application/vnd.openxmlformats-officedocument.wordprocessingml.document' "
            "or mimeType='text/plain' "
            "or mimeType='application/vnd.google-apps.document')"
        )
        results = (
            self.service.files()
            .list(q=query, spaces="drive", fields="files(id, name, mimeType)")
            .execute()
        )
        items = results.get("files", [])
        return [DriveFile(id=i["id"], name=i["name"], mime_type=i["mimeType"]) for i in items]

    def download_file(self, drive_file: DriveFile) -> Tuple[str, str]:
        """
        Download a drive file and return (local_path, original_name).
        Google Docs are exported to docx for easier parsing.
        """
        export_map = {
            "application/vnd.google-apps.document": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        }
        is_export = drive_file.mime_type in export_map

        if is_export:
            request = self.service.files().export_media(
                fileId=drive_file.id, mimeType=export_map[drive_file.mime_type]
            )
            extension = ".docx"
        else:
            request = self.service.files().get_media(fileId=drive_file.id)
            extension = self._extension_for_mime(drive_file.mime_type)

        fd, temp_path = tempfile.mkstemp(suffix=extension)
        os.close(fd)
        with io.FileIO(temp_path, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return temp_path, drive_file.name

    @staticmethod
    def _extension_for_mime(mime_type: str) -> str:
        if mime_type == "application/pdf":
            return ".pdf"
        if mime_type == "text/plain":
            return ".txt"
        if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            return ".docx"
        return ""

