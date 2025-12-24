"""
Convert Keras model directly to TensorFlow.js format
Using the simpler save_keras_model method
"""
import os
import sys
import tensorflow as tf

print("=" * 60)
print("Converting Keras Model to TensorFlow.js Format")
print("=" * 60)

# Load the model
print("\n1. Loading Keras model...")
model_path = 'model/model.h5'
if not os.path.exists(model_path):
    print(f"ERROR: Model file not found: {model_path}")
    sys.exit(1)

model = tf.keras.models.load_model(model_path)
print("Model loaded successfully!")

# Try direct Keras conversion
print("\n2. Attempting direct Keras to TensorFlow.js conversion...")
try:
    # Try the simpler save_keras_model method
    import tensorflowjs as tfjs
    
    output_dir = 'public/model'
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"   Converting Keras model directly...")
    print(f"   Output directory: {output_dir}")
    
    # Use save_keras_model which is simpler
    tfjs.converters.save_keras_model(model, output_dir)
    
    print(f"\nSUCCESS! Model converted to TensorFlow.js format!")
    print(f"\nFiles created in '{output_dir}':")
    for f in sorted(os.listdir(output_dir)):
        file_path = os.path.join(output_dir, f)
        if os.path.isfile(file_path):
            size = os.path.getsize(file_path)
            print(f"   - {f} ({size:,} bytes)")
    
    # Copy labels.json if it exists
    labels_src = 'model/labels.json'
    labels_dst = os.path.join(output_dir, 'labels.json')
    if os.path.exists(labels_src):
        import shutil
        shutil.copy2(labels_src, labels_dst)
        print(f"   - labels.json (copied)")
    
    print("\n" + "=" * 60)
    print("Conversion completed successfully!")
    print("=" * 60)
    print(f"\nThe model is now available at: {output_dir}/model.json")
    print("The web app should now be able to load the trained model!")
    
except ImportError as e:
    print(f"\nImport error: {e}")
    print("\nTrying to install missing dependencies...")
    print("Please run: pip install tensorflowjs")
    sys.exit(1)
    
except Exception as e:
    print(f"\nConversion error: {e}")
    print("\nError details:")
    import traceback
    traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("CONVERSION FAILED")
    print("=" * 60)
    print("\nThe model is saved as Keras .h5 format.")
    print("You may need to resolve dependency conflicts.")
    sys.exit(1)

print("\nDone!")

