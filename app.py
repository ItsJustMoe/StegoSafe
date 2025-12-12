import os
import logging
from flask import Flask, request, send_file, render_template, flash, redirect, url_for, session
from werkzeug.utils import secure_filename
from pathlib import Path
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', os.urandom(24).hex())
app.config['UPLOAD_FOLDER'] = Path("uploads")
app.config['MODIFIED_FOLDER'] = Path("modified")
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB limit for uploads
app.config['ALLOWED_EXTENSIONS'] = set(['*'])  # Allow all file types

# Create directories if they don't exist
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)
app.config['MODIFIED_FOLDER'].mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_unique_filename(original_filename):
    """Generate a unique filename to prevent overwriting files."""
    filename = secure_filename(original_filename)
    unique_id = uuid.uuid4().hex[:8]
    return f"{unique_id}_{filename}"


def embed_message(carrier_path, message_path, start_bit, periodicity, mode="fixed"):
    """
    Embed a message file into a carrier file using bit manipulation.
    
    Args:
        carrier_path: Path to the carrier file
        message_path: Path to the message file
        start_bit: Bit position to start embedding from
        periodicity: Interval between bits to modify (integer or list of integers)
        mode: Mode of operation ("fixed" or "variable")
        
    Returns:
        Path to the modified carrier file
    """
    try:
        with open(carrier_path, "rb") as carrier, open(message_path, "rb") as message:
            carrier_data = bytearray(carrier.read())
            message_data = message.read()
        
        # Get message size for later extraction reference
        message_size = len(message_data)
        
        # Convert message to bit string
        message_bits = ''.join(f'{byte:08b}' for byte in message_data)
        msg_index = 0
        
        # Initialize periodicity
        if isinstance(periodicity, list):
            L = periodicity[0]
            periodicity_idx = 0
        else:
            L = periodicity
        
        # Embed message bits
        for i in range(start_bit, len(carrier_data) * 8):
            if msg_index >= len(message_bits):
                break
                
            # Calculate byte and bit positions
            byte_idx = i // 8
            bit_idx = 7 - (i % 8)
            
            # Skip to next position based on periodicity
            if (i - start_bit) % L != 0:
                continue
                
            # Embed one bit of the message
            carrier_data[byte_idx] = (carrier_data[byte_idx] & ~(1 << bit_idx)) | (int(message_bits[msg_index]) << bit_idx)
            msg_index += 1
            
            # Update periodicity if using variable mode
            if isinstance(periodicity, list):
                periodicity_idx = (periodicity_idx + 1) % len(periodicity)
                L = periodicity[periodicity_idx]
        
        # Create a unique name for the modified file
        output_filename = get_unique_filename(os.path.basename(carrier_path))
        modified_path = app.config['MODIFIED_FOLDER'] / output_filename
        
        # Write modified data and message metadata
        with open(modified_path, "wb") as modified_file:
            modified_file.write(carrier_data)
            
        # Store metadata in session for easy extraction
        session['last_embed'] = {
            'filename': output_filename,
            'start_bit': start_bit,
            'periodicity': periodicity,
            'message_length': message_size,
            'mode': mode
        }
            
        return modified_path, message_size
        
    except Exception as e:
        logger.error(f"Error in embed_message: {str(e)}")
        raise


def extract_message(modified_path, start_bit, periodicity, message_length, mode="fixed"):
    """
    Extract a previously embedded message from a modified carrier file.
    
    Args:
        modified_path: Path to the modified carrier file
        start_bit: Bit position where embedding started
        periodicity: Interval between modified bits (integer or list of integers)
        message_length: Length of the original message in bytes
        mode: Mode of operation ("fixed" or "variable")
        
    Returns:
        Path to the extracted message file
    """
    try:
        with open(modified_path, "rb") as modified_file:
            modified_data = modified_file.read()
        
        message_bits = []
        
        # Initialize periodicity
        if isinstance(periodicity, list):
            L = periodicity[0]
            periodicity_idx = 0
        else:
            L = periodicity
        
        # Track bits processed
        bits_processed = 0
        
        # Extract message bits
        for i in range(start_bit, len(modified_data) * 8):
            # Skip to next position based on periodicity
            if (i - start_bit) % L != 0:
                continue
                
            if len(message_bits) >= message_length * 8:
                break
                
            # Extract bit
            byte_idx = i // 8
            bit_idx = 7 - (i % 8)
            message_bits.append((modified_data[byte_idx] >> bit_idx) & 1)
            bits_processed += 1
            
            # Update periodicity if using variable mode
            if isinstance(periodicity, list):
                periodicity_idx = (periodicity_idx + 1) % len(periodicity)
                L = periodicity[periodicity_idx]
        
        # Convert bits to bytes
        extracted_bytes = bytearray()
        for i in range(0, len(message_bits), 8):
            # Handle potential incomplete byte at the end
            if i + 8 <= len(message_bits):
                byte_bits = message_bits[i:i+8]
                byte_val = int(''.join(map(str, byte_bits)), 2)
                extracted_bytes.append(byte_val)
        
        # Generate unique filename for extracted message
        extracted_filename = f"extracted_{uuid.uuid4().hex[:8]}.bin"
        extracted_path = app.config['MODIFIED_FOLDER'] / extracted_filename
        
        with open(extracted_path, "wb") as extracted_file:
            extracted_file.write(extracted_bytes)
            
        return extracted_path
        
    except Exception as e:
        logger.error(f"Error in extract_message: {str(e)}")
        raise


def parse_periodicity(periodicity_str):
    """Parse periodicity from string to appropriate type."""
    try:
        if "," in periodicity_str:
            return [int(p.strip()) for p in periodicity_str.split(",")]
        else:
            return int(periodicity_str)
    except ValueError:
        # Default to 8 if invalid input
        logger.warning(f"Invalid periodicity value: {periodicity_str}. Using default value 8.")
        return 8


@app.route("/", methods=["GET"])
def index():
    """Render the main page."""
    # Get last embedding metadata if available
    last_embed = session.get('last_embed', None)
    return render_template("index.html", last_embed=last_embed)


@app.route("/embed", methods=["POST"])
def embed():
    """Handle file embedding requests."""
    try:
        if "carrier" not in request.files or "message" not in request.files:
            flash("Missing required files", "error")
            return redirect(url_for("index"))
        
        carrier = request.files["carrier"]
        message = request.files["message"]
        
        if carrier.filename == "" or message.filename == "":
            flash("No file selected", "error")
            return redirect(url_for("index"))
        
        # Get parameters
        start_bit = int(request.form.get("start_bit", 0))
        periodicity_str = request.form.get("periodicity", "8")
        mode = request.form.get("mode", "fixed")
        
        # Parse periodicity
        periodicity = parse_periodicity(periodicity_str)
        
        # Save uploaded files with unique names
        carrier_filename = get_unique_filename(carrier.filename)
        message_filename = get_unique_filename(message.filename)
        
        carrier_path = app.config['UPLOAD_FOLDER'] / carrier_filename
        message_path = app.config['UPLOAD_FOLDER'] / message_filename
        
        carrier.save(carrier_path)
        message.save(message_path)
        
        # Embed message
        modified_path, message_size = embed_message(carrier_path, message_path, start_bit, periodicity, mode)
        
        # Flash success message with extraction details
        flash(f"Message embedded successfully! Message size: {message_size} bytes", "success")
        
        return send_file(modified_path, as_attachment=True, download_name=os.path.basename(modified_path))
        
    except Exception as e:
        logger.error(f"Error in embed route: {str(e)}")
        flash(f"An error occurred: {str(e)}", "error")
        return redirect(url_for("index"))


@app.route("/extract", methods=["POST"])
def extract():
    """Handle message extraction requests."""
    try:
        if "carrier" not in request.files:
            flash("Missing carrier file", "error")
            return redirect(url_for("index"))
        
        carrier = request.files["carrier"]
        
        if carrier.filename == "":
            flash("No file selected", "error")
            return redirect(url_for("index"))
        
        # Get parameters
        start_bit = int(request.form.get("start_bit", 0))
        periodicity_str = request.form.get("periodicity", "8")
        mode = request.form.get("mode", "fixed")
        
        # Message length is required
        if not request.form.get("message_length"):
            flash("Message length is required for extraction", "error")
            return redirect(url_for("index"))
            
        message_length = int(request.form.get("message_length"))
        
        # Parse periodicity
        periodicity = parse_periodicity(periodicity_str)
        
        # Save uploaded file
        carrier_filename = get_unique_filename(carrier.filename)
        carrier_path = app.config['UPLOAD_FOLDER'] / carrier_filename
        carrier.save(carrier_path)
        
        # Extract message
        extracted_path = extract_message(carrier_path, start_bit, periodicity, message_length, mode)
        
        flash("Message extracted successfully!", "success")
        
        return send_file(extracted_path, as_attachment=True, download_name=os.path.basename(extracted_path))
        
    except Exception as e:
        logger.error(f"Error in extract route: {str(e)}")
        flash(f"An error occurred: {str(e)}", "error")
        return redirect(url_for("index"))


@app.route("/help")
def help_page():
    """Render the help page with documentation."""
    return render_template("help.html")


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file size exceeding the limit."""
    flash("File too large. Maximum size is 16MB.", "error")
    return redirect(url_for("index"))


@app.errorhandler(404)
def page_not_found(error):
    """Handle 404 errors."""
    return render_template("404.html"), 404


if __name__ == "__main__":
    # Use environment variables for configuration in production
    debug_mode = os.environ.get('DEBUG', 'False').lower() == 'true'
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', 5000))
    
    app.run(debug=debug_mode, host=host, port=port)