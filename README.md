# ECG Digitizer Web Interface

A professional web interface for digitizing printed ECG (electrocardiogram) images into digital signals using advanced AI-powered deep learning models.

## 🚀 Features

- **🧠 AI-Powered Processing**: Advanced deep learning models for accurate ECG signal extraction
- **📊 Professional UI**: Modern, responsive web interface built with Bootstrap 5
- **📁 Batch Processing**: Upload and process multiple ECG images simultaneously
- **⚡ Real-time Progress**: Live status updates and progress tracking
- **💾 Easy Downloads**: Download digitized results in CSV format
- **📱 Mobile Friendly**: Works seamlessly on desktop, tablet, and mobile devices

## 📋 Supported Formats

- **Input**: PNG, JPG, JPEG images (max 16MB per file)
- **Output**: CSV files (digital signals), JSON files (metadata)
- **Signal Units**: Microvolts (µV)
- **Sampling Rate**: 500 Hz

## 🛠️ Installation

### Prerequisites

- Python 3.8 or higher
- Git

### Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/dhruv121988/ecg_digatiliser.git
   cd ecg_digatiliser
   ```

2. **Create and activate virtual environment**:
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Download model weights** (if using Open-ECG-Digitizer backend):
   ```bash
   git lfs install
   git lfs pull
   ```

## 🚀 Quick Start

1. **Start the web application**:
   ```bash
   python app.py
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:5000
   ```

3. **Upload ECG images**:
   - Drag and drop ECG images onto the upload area
   - Or click "Select Files" to browse

4. **Start digitization**:
   - Click "Start Digitization"
   - Monitor real-time progress
   - Download results when complete

## 📁 Project Structure

```
ecg_digitizer_web/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/            # HTML templates
│   ├── base.html        # Base template
│   ├── index.html       # Home page
│   ├── results.html     # Results page
│   ├── jobs.html        # Job history
│   └── error.html       # Error page
├── uploads/             # Uploaded ECG images
└── outputs/             # Processed results
```

## 🔧 Configuration

The application can be configured through environment variables or by modifying `app.py`:

- `UPLOAD_FOLDER`: Directory for uploaded files (default: 'uploads')
- `OUTPUT_FOLDER`: Directory for processed results (default: 'outputs')
- `MAX_CONTENT_LENGTH`: Maximum file size in bytes (default: 16MB)

## 📊 API Endpoints

- `GET /`: Home page
- `POST /upload`: Upload ECG images for processing
- `GET /status/<job_id>`: Check processing status
- `GET /results/<job_id>`: View processing results
- `GET /download/<job_id>/<filename>`: Download processed files
- `GET /jobs`: View job history

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Based on the Open-ECG-Digitizer project
- Uses advanced deep learning models for ECG signal extraction
- Built with Flask, Bootstrap 5, and modern web technologies

## 📞 Support

For support, please open an issue on GitHub or contact the maintainers.

---

**Note**: This web interface provides a user-friendly way to interact with ECG digitization models. For research or clinical use, please ensure proper validation of results.
