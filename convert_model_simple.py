import os
import tensorflow as tf

print("Loading Keras model...")
model = tf.keras.models.load_model('model/model.h5')
print("Model loaded!")

# Save as SavedModel first (this works)
saved_model_dir = 'model/temp_saved_model'
print(f"\nSaving as SavedModel to {saved_model_dir}...")
model.save(saved_model_dir, save_format='tf')
print("SavedModel created!")

# Now try to use tensorflowjs converter on SavedModel
print("\nAttempting TensorFlow.js conversion...")
try:
    # Import only what we need
    from tensorflowjs.converters import tf_saved_model_conversion_v2
    import shutil
    
    # Convert SavedModel to TensorFlow.js
    output_dir = 'public/model'
    os.makedirs(output_dir, exist_ok=True)
    
    # Use the converter directly
    tf_saved_model_conversion_v2.convert_tf_saved_model(
        saved_model_dir,
        output_dir,
        signature_def='serving_default',
        saved_model_tags='serve'
    )
    
    print(f"✓ Successfully converted to TensorFlow.js format in {output_dir}!")
    print("Files created:")
    for f in os.listdir(output_dir):
        print(f"  - {f}")
    
    # Clean up temp SavedModel
    shutil.rmtree(saved_model_dir)
    print(f"\nCleaned up temporary SavedModel directory")
    
except Exception as e:
    print(f"Error: {e}")
    print("\nTrying alternative: direct keras conversion...")
    try:
        # Try importing just the keras converter
        import sys
        # Temporarily disable decision forests import
        sys.modules['tensorflow_decision_forests'] = None
        
        from tensorflowjs.converters import keras_tfjs_loader
        from tensorflowjs.converters import keras_h5_conversion
        
        output_dir = 'public/model'
        os.makedirs(output_dir, exist_ok=True)
        
        keras_h5_conversion.h5_to_tfjs('model/model.h5', output_dir)
        print(f"✓ Converted using alternative method!")
        
    except Exception as e2:
        print(f"Alternative also failed: {e2}")
        print("\nYou may need to convert manually or use online converter")

print("\nDone!")

