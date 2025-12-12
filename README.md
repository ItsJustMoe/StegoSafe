# Steganography Tool

A web-based application for hiding messages in files using bit manipulation techniques.

## Overview

This steganography tool allows you to embed secret messages inside carrier files and later extract those messages using the same parameters. It supports both fixed and variable bit periodicity patterns, making hidden data harder to detect.

## Features

- Embed any file inside any other file
- Extract hidden messages using specified parameters
- Configurable start bit position
- Support for fixed and variable periodicity patterns
- Web interface for easy usage
- Automatic file handling and download

## Requirements

- Python 3.6+
- Flask
- Werkzeug

## Installation

1. Clone the repository or download the source code
2. Install the required packages:

```
pip install flask werkzeug
```

## Running the Application

1. Open a terminal/command prompt
2. Navigate to the project directory
3. Set up environment variables (optional):
   - `SECRET_KEY`: For session security (defaults to a random value)
   - `DEBUG`: Set to 'true' for development mode (defaults to 'false')
   - `HOST`: Host address to bind (defaults to '127.0.0.1')
   - `PORT`: Port to use (defaults to 5000)

4. Run the application:

```
python app.py
```

5. Open a web browser and navigate to `http://127.0.0.1:5000` (or the custom host/port you specified)

## Usage Guide

### Embedding a Message

1. Select a carrier file (any type of file)
2. Select a message file (the secret file to hide)
3. Configure parameters:
   - **Start Bit**: Number of bits to skip at the beginning of the carrier file
     - For text files: 0 (no need to skip)
     - For images, videos, or documents: 1000-5000 (to skip the header)
   - **Periodicity**: Interval between bits to modify
     - Fixed mode: Single value (e.g., "8")
     - Variable mode: Comma-separated values (e.g., "8,16,28")
   - **Mode**: "fixed" or "variable"
4. Click "Embed Message"
5. Save the modified carrier file

### Extracting a Message

1. Select the modified carrier file
2. Enter the same parameters used during embedding:
   - **Start Bit**: Same value used during embedding
   - **Periodicity**: Same pattern used during embedding
   - **Message Length**: Size of the original message in bytes
   - **Mode**: Same mode used during embedding
3. Click "Extract Message"
4. Save the extracted message file

## Considerations

- Carrier files should be significantly larger than message files
- Increasing the periodicity value reduces the chance of detection but limits the size of messages that can be hidden
- Keep track of the parameters used for embedding, as they're required for extraction
- The application automatically stores the last embedding session parameters in your browser

## File Structure

- `/uploads`: Temporary storage for uploaded files
- `/modified`: Storage for modified carrier files and extracted messages

## Limitations

- Maximum file size: 16MB
- File modifications may be more noticeable in smaller or highly compressed files

## Security Considerations

- This tool is intended for educational purposes
- Files are temporarily stored on the server
- No encryption is applied to the hidden message

## Citation

- All work referenced is my own, from similar assignments given in Networks, Databases, and other work I've done in the past.
