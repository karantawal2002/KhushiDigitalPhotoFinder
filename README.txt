KHUSHI DIGITAL – AI + MANUAL SMART PHOTO FINDER
Version 3.0 | Windows 10/11 64-bit

WHAT IS INCLUDED
- KHUSHI DIGITAL supplied logo and Windows icon
- Scan all detected local drives or selected drives
- Add and scan a custom folder (includes subfolders)
- Insert a real sample photo and display its actual preview
- Visual similarity search and AI face similarity search
- Manual file-name/path search against the local photo index
- Pause, Resume, Stop and Reset controls
- Recent search history
- Result rows show thumbnails generated from the real original files only
- Open original photo, open original folder, copy original file path
- Google Drive upload and share-link creation for a selected result
- SQLite local index stored under %LOCALAPPDATA%\KhushiDigitalPhotoFinder

IMPORTANT FIRST USE
1. Install and open the application.
2. Select one or more drives on the left. For a specific folder, click Add Folder.
3. Insert a sample photo, then click Start Search. The selected drives are scanned and indexed before visual matches are displayed.
4. For AI Face Search, first scan/index the folders/drives so face descriptors can be stored. Face matching is approximate and does not prove identity.
5. Subsequent searches use the local index and are faster. Changed/new files are updated during a scan.

GOOGLE DRIVE LINK SETUP (one-time)
1. In Google Cloud Console, create/select a project and enable Google Drive API.
2. Configure OAuth consent screen for your account.
3. Create an OAuth Client ID with application type Desktop app and download the JSON file.
4. In this application, select a result and click Create Google Drive Link. Choose that client_secret JSON file.
5. Sign in to Google in the browser and grant access. The selected original file is uploaded; a share link is copied to clipboard.
6. The app stores its OAuth token locally in %LOCALAPPDATA%\KhushiDigitalPhotoFinder\google_token.json.

Google Workspace policies may block public link sharing. The app requests an anyone-with-link reader permission; if the account blocks this, upload may succeed but link sharing will report an error.

PRIVACY / ORIGINAL FILES
- Original local files are not moved, renamed, edited or deleted by scanning.
- Preview thumbnails are made from the real selected/search-result image files. If a file cannot be decoded, no fake preview is substituted.
- The only cloud transfer is a file the user explicitly selects for Google Drive upload.
- Face model files are downloaded from the OpenCV Zoo on first scan when internet is available. If they cannot be downloaded, normal indexing continues; AI Face Search requires the models.
- Windows protected/system folders are skipped. Some locked or unsupported files may be skipped.

BUILD WINDOWS INSTALLER
GitHub Actions workflow: .github/workflows/build.yml
Push the folder contents to the main branch or run the workflow manually. It builds a Windows installer artifact named KHUSHI-DIGITAL-Setup-v3.


V4 FACE DETECTION UPDATE
- Lower YuNet confidence threshold for better recall.
- EXIF-correct image loading and support for Windows paths with non-English characters.
- Multi-scale detection retries for smaller faces.
- Face-not-found message includes practical guidance.
