"""
Convert Keras model to TensorFlow.js format
This script works around dependency conflicts by using a minimal approach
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

# Save as SavedModel format first (this works)
print("\n2. Saving as SavedModel format...")
saved_model_dir = 'model/temp_saved_model'
if os.path.exists(saved_model_dir):
    import shutil
    shutil.rmtree(saved_model_dir)

model.save(saved_model_dir, save_format='tf')
print(f"SavedModel created at: {saved_model_dir}")

# Try to convert using tensorflowjs
print("\n3. Attempting TensorFlow.js conversion...")
try:
    # Try importing tensorflowjs converters directly
    import tensorflowjs.converters.tf_saved_model_conversion_v2 as tf_saved_model_converter
    
    output_dir = 'public/model'
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"   Converting SavedModel to TensorFlow.js format...")
    print(f"   Output directory: {output_dir}")
    
    # Convert SavedModel to TensorFlow.js Graph Model
    tf_saved_model_converter.convert_tf_saved_model(
        saved_model_dir,
        output_dir,
        signature_def='serving_default',
        saved_model_tags='serve'
    )
    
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
    
    # Clean up temp SavedModel
    import shutil
    shutil.rmtree(saved_model_dir)
    print(f"\nCleaned up temporary SavedModel directory")
    
    print("\n" + "=" * 60)
    print("Conversion completed successfully!")
    print("=" * 60)
    print(f"\nThe model is now available at: {output_dir}/model.json")
    print("The web app should now be able to load the trained model!")
    
except ImportError as e:
    print(f"\nImport error: {e}")
    print("\nTrying alternative conversion method...")
    
    try:
        # Alternative: Use keras_h5_conversion directly
        from tensorflowjs.converters import keras_h5_conversion
        
        output_dir = 'public/model'
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"   Converting H5 model directly...")
        keras_h5_conversion.h5_to_tfjs(model_path, output_dir)
        
        print(f"\nSUCCESS! Model converted using alternative method!")
        
    except Exception as e2:
        print(f"\nAlternative method also failed: {e2}")
        print("\n" + "=" * 60)
        print("CONVERSION FAILED")
        print("=" * 60)
        print("\nThe model is saved as SavedModel format.")
        print("You can try converting it manually using:")
        print(f"  tensorflowjs_converter --input_format=tf_saved_model {saved_model_dir} {output_dir}")
        print("\nOr use an online converter tool.")
        sys.exit(1)
        
except Exception as e:
    print(f"\nConversion error: {e}")
    print("\nError details:")
    import traceback
    traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("CONVERSION FAILED")
    print("=" * 60)
    print(f"\nSavedModel is available at: {saved_model_dir}")
    print("You can try converting it manually or use an online converter.")
    sys.exit(1)

print("\nDone!")

