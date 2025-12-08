# Multimedia Content Automation Pipeline and Dashboard

> Automated pipeline for organizing and migrating travel media content from Google Drive with intelligent metadata extraction and interactive analytics dashboard.

## Table of Contents

- [Installation](#installation)
  - [Pre-Requisites](#pre-requisites)
  - [Setup](#setup)
  - [Run](#run)
- [How It Works](#how-it-works)
- [Assumptions](#assumptions)
- [Design Choices](#design-choices)
- [Results and Evidence](#results-and-evidence)

---

## Installation

### Pre-Requisites

Before setting up the project, ensure you have the following installed:

- **Docker** (v20.10 or higher)
- **Docker Compose** (v2.0 or higher)
- **Python 3.9+** (for running the dashboard)
- **Google Cloud Platform account** (for Google Drive API access)
- **Git** (for cloning the repository)

### Setup

#### 1. Clone the Repository

```bash
git clone <repository-url>
cd content-automation-pipeline

# Create required directories for Docker volume mounts
mkdir -p dags logs config credentials data
```

#### 2. Setup Google Drive API

**Enable Google Drive API:**
1. Go to [Google Cloud Console](https://cloud.google.com)
2. Create a new project or select an existing one
3. Navigate to **APIs & Services** → **Library**
4. Search for "Google Drive API" and enable it

**Create Service Account Credentials:**
1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **Service Account**
3. Fill in service account details and create
4. Assign IAM role: **Editor**
5. Go to the service account and create a JSON key
6. Download the credentials file

**Setup Credentials File:**
1. Rename the downloaded file to `google-drive-credentials.json`
2. Place it in the `/credentials` directory:
   ```bash
   mkdir -p credentials
   mv ~/Downloads/your-credentials.json credentials/google-drive-credentials.json
   ```

#### 3. Grant Drive Access

**Provide Access to Service Account:**
1. Note your service account email (found in credentials JSON or GCP Console)
   - Format: `your-service-account@your-project.iam.gserviceaccount.com`
2. In Google Drive, share both **source** and **destination** folders with this email
3. Grant **Editor** permissions

> **Important**: Keep note of your source and destination folder IDs - you'll need them in Step 5 (Configure Airflow Variables)

#### 4. Setup Airflow

**Download Docker Compose Configuration:**
```bash
# Already included in the repository
# Verify file exists:
ls docker-compose.yaml
```

**Create Environment File:**

⚠️ **NOTE**: Create a `.env` file in the project root with the following variables:

```bash
# Create .env file
cat > .env << 'EOF'
# Airflow Configuration
AIRFLOW_UID=50000
AIRFLOW_IMAGE_NAME=apache/airflow:3.1.3
_PIP_ADDITIONAL_REQUIREMENTS=

# Optional: Custom paths
# AIRFLOW_PROJ_DIR=.
# ENV_FILE_PATH=.env
EOF
```

**Initialize Airflow:**
```bash
# Initialize the database and create admin user
docker compose up airflow-init
```

Wait for the initialization to complete. You should see a message: `airflow-init_1 exited with code 0`

**Start Airflow Services:**
```bash
# Start all Airflow services in detached mode
docker compose up -d
```

**Verify Airflow is Running:**
1. Open browser and navigate to: http://localhost:8080
2. Login with default credentials:
   - **Username**: `airflow`
   - **Password**: `airflow`

#### 5. Configure Airflow Variables

**Edit Variables File:**

Before importing, you must configure your Google Drive folder IDs in `variables.json`:

1. Open `variables.json` in a text editor
2. Locate the `GOOGLE_DRIVE_CONN` section
3. Replace the placeholder folder IDs with your actual Google Drive folder IDs:
   ```json
   "GOOGLE_DRIVE_CONN": {
     "CONN_ID": "google_drive_default",
     "FOLDER_IDS": {
       "SOURCE": "your-source-folder-id-here",
       "DESTINATION": "your-destination-folder-id-here"
     }
   }
   ```

**How to find Google Drive Folder IDs:**
- Open the folder in Google Drive
- Copy the ID from the URL: `https://drive.google.com/drive/folders/YOUR_FOLDER_ID_HERE`
- The folder ID is the long string after `/folders/`

**Import Variables:**

After editing `variables.json`, import it into Airflow:

1. In Airflow UI, go to **Admin** → **Variables**
2. Click **Choose File** and select `variables.json` from the project root
3. Click **Import Variables**

Alternatively, use the CLI:
```bash
docker compose exec airflow-apiserver airflow variables import /opt/airflow/variables.json
```

#### 6. Setup Airflow Connection

**Add Google Drive Connection:**
1. In Airflow UI, go to **Admin** → **Connections**
2. Click **+** (Add a new record)
3. Fill in the following details:
   - **Connection Id**: `google_drive_default`
   - **Connection Type**: `Google Cloud`
   - **Keyfile Path**: `/opt/airflow/credentials/your-credentials-file.json`
   - **Scopes**: `https://www.googleapis.com/auth/drive`
4. Click **Save**

#### 7. Setup Dashboard

**Install Dashboard Dependencies:**
```bash
cd dashboard
pip install -r requirements.txt
```

#### 8. Verify Required Directories

**Important**: Before running `docker compose up`, ensure the following directories exist in the project root. Docker will mount these directories to the Airflow container:

```bash
# Create required directories if they don't exist
mkdir -p dags logs config credentials data
```

**Required Directory Structure:**
```
content-automation-pipeline/
├── dags/               # Airflow DAG definitions and utilities
├── logs/               # Airflow task logs
├── config/             # Airflow configuration files
├── credentials/        # Google Drive API credentials
└── data/               # SQLite database and data files
```

> **Note**: If these directories are missing, Docker Compose will create them with root ownership, which may cause permission issues. Creating them beforehand ensures proper ownership.

---

### Run

#### Running the Pipeline

**Start Airflow (if not already running):**
```bash
docker compose up -d
```

**Trigger DAG Manually:**
1. Go to Airflow UI: http://localhost:8080
2. Find DAG: `UNRAVEL_CA_PIPELINE`
3. Toggle the DAG to **ON** (unpause)
4. Click the **Play** button → **Trigger DAG**

**Monitor Progress:**
- Click on the DAG name to view the Graph/Grid view
- Check task logs by clicking on individual tasks

**Stop Airflow:**
```bash
docker compose down
```

#### Running the Dashboard

```bash
# From project root
python dashboard/app.py
```

The dashboard will be available at: http://127.0.0.1:8050

**Dashboard Features:**
- Total files and storage statistics
- Geographic coverage analysis
- Daily content ingestion trends
- Video duration distribution
- Content quality metrics
- Interactive world map visualization

---

## How It Works

The pipeline automates the organization and migration of travel media content through the following workflow:

### Pipeline Architecture

![Pipeline Diagram](screenshots/diagram.png)

### Process Flow

1. **Source Detection** (`check_files_in_source`)
   - Connects to Google Drive source location
   - Traverses folder hierarchy using BFS algorithm
   - Validates folder structure (date/country/city format)
   - Validates file types (images and videos only)
   - Detects and skips orphan files
   - Checks against processed files database to avoid duplicates
   - Returns list of valid files for processing

2. **Metadata Extraction** (`extract_metadata`)
   - Initializes SQLite database (if first run)
   - Reads batch information from source traversal
   - For each file:
     - Extracts basic info from file path (date, country, city, item)
     - Fetches metadata from Google Drive API (size, created time)
     - Extracts media-specific metadata:
       - **Images**: dimensions, camera info, GPS coordinates
       - **Videos**: dimensions, duration
   - Stores metadata in `file_metadata` table
   - Marks files as processed in `processed_files` table

3. **File Migration** (`migrate_files`)
   - Creates organized folder structure in destination:
     - Format: `{media_type}/{country}/{city}/filename.ext`
     - For country-level files: `{media_type}/{country}/filename.ext`
   - Checks for duplicate files in destination (skip if exists)
   - Moves files using Google Drive API
   - Updates `destination_path` in database
   - Logs migration statistics

4. **Cleanup** (`cleanup_task`)
   - Clears temporary batch information files
   - Resets batch ID for next run
   - Prepares system for next pipeline execution

### Data Flow

```
Google Drive Source
       ↓
   [Validation]
       ↓
 [Metadata Extraction] → SQLite Database
       ↓
 [Folder Creation]
       ↓
  [File Migration] → Google Drive Destination
       ↓
    [Cleanup]
       ↓
  [Dashboard] ← SQLite Database
```

### Key Technologies

- **Apache Airflow**: Workflow orchestration and scheduling
- **Google Drive API**: File operations and metadata extraction
- **SQLite**: Metadata storage and query engine
- **Plotly Dash**: Interactive dashboard and visualizations
- **Docker**: Containerized deployment

---

## Assumptions

<!-- Content to be added based on project requirements and constraints -->

---

## Design Choices

<!-- Content to be added to explain architectural and implementation decisions -->

---

## Results and Evidence

### Test Source Structure

The source location used for testing the pipeline contains media files organized by date, country, and city:

![Test Source](screenshots/test_source.png)
*Source folder structure: `YYYY-MM-DD/Country/City/filename.ext`*

---

### Airflow DAG Execution

![DAG Run](screenshots/check_files_in_source.png)

#### Task Breakdown

**1. Check Files in Source** (`check_files_in_source`)

![Check Files Task](screenshots/check_files_in_source.png)

- **Purpose**: Scans source Google Drive for new files
- **Functions**: 
  - Validates folder structure
  - Filters valid media files (images/videos)
  - Detects orphan files
  - Checks for already processed files
- **Output**: Batch of valid files ready for processing
- **Short-Circuit**: If no new files found, pipeline stops here

---

**2. Extract Metadata** (`extract_metadata`)

![Extract Metadata Task](screenshots/extract_metadata.png)

- **Purpose**: Extracts and stores comprehensive file metadata
- **Functions**:
  - Initializes database (first run)
  - Parses file paths for location data
  - Fetches Google Drive API metadata
  - Extracts image/video specific properties
  - Stores in SQLite database
- **Output**: Database populated with file information

---

**3. Migrate Files** (`migrate_files`)

![Migrate Files Task](screenshots/migrate_files.png)

- **Purpose**: Organizes and moves files to destination
- **Functions**:
  - Creates folder hierarchy (`media_type/country/city/`)
  - Checks for duplicate files
  - Moves files to organized structure
  - Updates destination paths in database
- **Output**: Files migrated to organized destination structure

---

**4. Cleanup Task** (`cleanup_task`)

![Cleanup Task](screenshots/cleanup_task.png)

- **Purpose**: Cleanup and reset for next run
- **Functions**:
  - Removes temporary batch files
  - Resets batch ID
  - Prepares system for next execution
- **Output**: Clean state ready for next pipeline run

---

### Destination Structure

After successful migration, files are organized in the destination location:

**Outer Structure:**

![Destination Outer](screenshots/ca_destination-outer.png)
*Top-level folders separated by media type*

**Videos Folder:**

![Destination Videos](screenshots/ca_destination-videos.png)
*Videos organized by country and city: `video/Country/City/`*

**Images Folder:**

![Destination Images](screenshots/ca_destination-images.png)
*Images organized by country and city: `image/Country/City/`*

---

### Dashboard Analytics

**Dashboard Overview:**

![Dashboard 1](screenshots/dashboard-1.png)
*Summary statistics: total files, countries, cities, storage metrics*

![Dashboard 2](screenshots/dashboard-2.png)
*Daily content ingestion trends and video duration analysis*

![Dashboard 3](screenshots/dashboard-3.png)
*Interactive world map showing geographic distribution of content*

**Dashboard Features:**
- Real-time statistics from processed files
- Geographic coverage visualization
- Content quality and resolution metrics
- Video duration distribution
- Daily ingestion trends

---

## License

<!-- Add license information if applicable -->

## Contributors

<!-- Add contributor information if applicable -->

---

**Note**: For issues, feature requests, or contributions, please refer to the project repository or contact the maintainers.
