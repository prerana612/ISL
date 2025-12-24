# Model Conversion Guide

## Dependency Conflict Issue

There is a known dependency conflict between:
- **MediaPipe** (requires `protobuf < 5.0`, specifically `>=4.25.3`)
- **TensorFlow.js converter** (requires `protobuf >= 5.28.0` for newer versions)

This prevents direct conversion of the trained Keras model to TensorFlow.js format in the same environment.

## Current Status

- ✅ **Model Training**: Works perfectly with TensorFlow 2.15.0 and protobuf 4.25.8
- ✅ **Heuristic Detection**: The app uses improved heuristic-based gesture recognition as a fallback
- ❌ **TensorFlow.js Conversion**: Blocked by dependency conflicts

## Solutions

### Option 1: Use Online Converter (Recommended)

1. Train the model (already done - `model/model.h5` exists)
2. Use an online TensorFlow.js converter:
   - [TensorFlow.js Converter Online](https://convertmodel.com/)
   - Upload `model/model.h5`
   - Download the converted model files
   - Place them in `public/model/` directory

### Option 2: Separate Conversion Environment

Create a separate Python environment just for conversion:

```bash
# Create new virtual environment
python -m venv conversion_env
conversion_env\Scripts\activate  # Windows
# or
source conversion_env/bin/activate  # Linux/Mac

# Install only conversion dependencies (no MediaPipe)
pip install tensorflowjs tensorflow>=2.16.0

# Convert the model
python convert_keras_direct.py

# Deactivate and return to main environment
deactivate
```

### Option 3: Use SavedModel Format

The model is already saved in SavedModel format at `model/saved_model/`. You can try converting this using:

```bash
tensorflowjs_converter --input_format=tf_saved_model model/saved_model public/model
```

## Current Workaround

The application currently uses **heuristic-based gesture recognition** which has been significantly improved to recognize:
- Single-hand gestures: One, Fist, I Love You, Call, Like, Dislike, Four, Peace, Three, OK, Point, Gun, Take Photo
- Two-hand gestures: Heart, Timeout, Xsign, Holy

The heuristic mode works well and provides real-time gesture recognition without requiring the ML model.

## Files

- `model/model.h5` - Trained Keras model (ready for conversion)
- `model/labels.json` - Label mappings
- `model/saved_model/` - SavedModel format (alternative conversion source)
- `public/model/` - Target directory for TensorFlow.js model files

