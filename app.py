from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
import os
import sys
import json
import uuid
import threading
import time
from datetime import datetime
from werkzeug.utils import secure_filename
import shutil
from pathlib import Path

app = Flask(__name__)
app.secret_key = 'ecg-digitizer-secret-key-2024'

# Configuration
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'JPG', 'JPEG'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Create directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Global variables for tracking processing jobs
processing_jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def process_ecg_images(job_id, input_folder, output_folder):
    """Process ECG images using Open-ECG-Digitizer"""
    try:
        # Update job status
        processing_jobs[job_id]['status'] = 'processing'
        processing_jobs[job_id]['progress'] = 0
        
        # Import the digitizer (only when needed)
        from src.digitize import main as digitize_main
        from src.config.default import get_cfg
        
        # Create a temporary config file for this job
        config_content = f"""
MODEL:
  class_path: 'src.model.inference_wrapper.InferenceWrapper'
  KWARGS:
    config:
      SIGNAL_EXTRACTOR:
        class_path: 'src.model.signal_extractor.SignalExtractor'
        KWARGS: {{}}

      PERSPECTIVE_DETECTOR:
        class_path: 'src.model.perspective_detector.PerspectiveDetector'
        KWARGS:
          num_thetas: 250

      DEWARPER:
        class_path: 'src.model.dewarper.Dewarper'
        KWARGS:
          abs_peak_threshold: 0.1

      SEGMENTATION_MODEL:
        class_path: 'src.model.unet.UNet'
        weight_path: './weights/unet_weights_07072025.pt'
        KWARGS:
          num_in_channels: 3
          num_out_channels: 4
          dims: [32, 64, 128, 256, 320, 320, 320, 320]
          depth: 2

      CROPPER:
        class_path: 'src.model.cropper.Cropper'
        KWARGS:
          granularity: 80
          percentiles: [0.02, 0.98]

      PIXEL_SIZE_FINDER:
        class_path: 'src.model.pixel_size_finder.PixelSizeFinder'
        KWARGS:
          min_number_of_grid_lines: 30
          max_number_of_grid_lines: 70
          lower_grid_line_factor: 0.3

      LAYOUT_IDENTIFIER:
        class_path: 'src.model.lead_identifier.LeadIdentifier'
        config_path: 'src/config/lead_layouts_reduced.yml'
        unet_config_path: 'src/config/lead_name_unet.yml'
        unet_weight_path: './weights/lead_name_unet_weights_07072025.pt'
        KWARGS:
          debug: false
          device: 'cpu'
          possibly_flipped: false

    device: 'cpu'
    resample_size: 3000
    rotate_on_resample: true
    enable_timing: false
    apply_dewarping: false

DATA:
  images_path: '{input_folder}'
  image_extensions: ['.png', '.jpg', '.jpeg', '.JPG']
  output_path: '{output_folder}'
  save_mode: 'all'
  layout_should_include_substring: True
"""
        
        # Save temporary config
        temp_config_path = f'temp_config_{job_id}.yml'
        with open(temp_config_path, 'w') as f:
            f.write(config_content)
        
        # Change to Open-ECG-Digitizer directory
        original_cwd = os.getcwd()
        digitizer_path = os.path.join(os.path.dirname(__file__), '..', 'Open-ECG-Digitizer')
        os.chdir(digitizer_path)
        
        # Update progress
        processing_jobs[job_id]['progress'] = 25
        
        # Load and parse the config properly
        cfg = get_cfg(temp_config_path)
        
        # Run digitization with parsed config
        digitize_main(cfg)
        
        # Update progress
        processing_jobs[job_id]['progress'] = 75
        
        # Clean up temporary config
        os.chdir(original_cwd)
        if os.path.exists(temp_config_path):
            os.remove(temp_config_path)
        
        # Count processed files
        processed_files = []
        if os.path.exists(output_folder):
            for root, dirs, files in os.walk(output_folder):
                for file in files:
                    if file.endswith(('.csv', '.json', '.png')):
                        processed_files.append(file)
        
        # Update job status
        processing_jobs[job_id]['status'] = 'completed'
        processing_jobs[job_id]['progress'] = 100
        processing_jobs[job_id]['result'] = {
            'processed_files': len(processed_files),
            'files': processed_files[:10],  # Show first 10 files
            'output_path': output_folder
        }
        
    except Exception as e:
        # Update job status with error
        processing_jobs[job_id]['status'] = 'error'
        processing_jobs[job_id]['error'] = str(e)
        print(f"Error processing job {job_id}: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_files():
    if 'files[]' not in request.files:
        return jsonify({'error': 'No files selected'}), 400
    
    files = request.files.getlist('files[]')
    if not files or files[0].filename == '':
        return jsonify({'error': 'No files selected'}), 400
    
    # Create a unique job ID
    job_id = str(uuid.uuid4())
    
    # Create job-specific folders
    job_upload_folder = os.path.join(UPLOAD_FOLDER, job_id)
    job_output_folder = os.path.join(OUTPUT_FOLDER, job_id)
    os.makedirs(job_upload_folder, exist_ok=True)
    os.makedirs(job_output_folder, exist_ok=True)
    
    # Save uploaded files
    uploaded_files = []
    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(job_upload_folder, filename)
            file.save(file_path)
            uploaded_files.append(filename)
    
    if not uploaded_files:
        return jsonify({'error': 'No valid ECG image files uploaded'}), 400
    
    # Initialize job tracking
    processing_jobs[job_id] = {
        'status': 'queued',
        'progress': 0,
        'uploaded_files': uploaded_files,
        'created_at': datetime.now().isoformat(),
        'input_folder': job_upload_folder,
        'output_folder': job_output_folder
    }
    
    # Start processing in background
    thread = threading.Thread(target=process_ecg_images, args=(job_id, job_upload_folder, job_output_folder))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'job_id': job_id,
        'message': f'Successfully uploaded {len(uploaded_files)} files',
        'files': uploaded_files
    })

@app.route('/status/<job_id>')
def get_status(job_id):
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    response = {
        'job_id': job_id,
        'status': job['status'],
        'progress': job['progress'],
        'uploaded_files': job.get('uploaded_files', []),
        'created_at': job.get('created_at')
    }
    
    if job['status'] == 'completed':
        response['result'] = job.get('result', {})
    elif job['status'] == 'error':
        response['error'] = job.get('error', 'Unknown error')
    
    return jsonify(response)

@app.route('/download/<job_id>/<filename>')
def download_file(job_id, filename):
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job_output_folder = processing_jobs[job_id]['output_folder']
    file_path = None
    
    # Search for the file in output folder and subfolders
    for root, dirs, files in os.walk(job_output_folder):
        if filename in files:
            file_path = os.path.join(root, filename)
            break
    
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(file_path, as_attachment=True)

@app.route('/results/<job_id>')
def results(job_id):
    if job_id not in processing_jobs:
        return render_template('error.html', message='Job not found'), 404
    
    job = processing_jobs[job_id]
    if job['status'] != 'completed':
        return render_template('error.html', message='Processing not completed'), 400
    
    # Get list of output files
    output_files = []
    job_output_folder = job['output_folder']
    if os.path.exists(job_output_folder):
        for root, dirs, files in os.walk(job_output_folder):
            for file in files:
                if file.endswith(('.csv', '.json', '.png')):
                    rel_path = os.path.relpath(os.path.join(root, file), job_output_folder)
                    output_files.append({
                        'name': file,
                        'path': rel_path,
                        'size': os.path.getsize(os.path.join(root, file))
                    })
    
    return render_template('results.html', 
                         job_id=job_id,
                         job=job,
                         output_files=output_files)

@app.route('/jobs')
def list_jobs():
    # Get recent jobs (limit to 20)
    recent_jobs = dict(list(processing_jobs.items())[-20:])
    return render_template('jobs.html', jobs=recent_jobs)

if __name__ == '__main__':
    print("Starting ECG Digitizer Web Interface...")
    print("Access the application at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
