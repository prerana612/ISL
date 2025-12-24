import os
import tensorflow as tf
import json

# Load the saved Keras model
print("Loading Keras model...")
model = tf.keras.models.load_model('model/model.h5')
print("Model loaded successfully!")

# Try to convert using tensorflowjs
try:
    import tensorflowjs as tfjs
    print("\nConverting to TensorFlow.js format...")
    tfjs.converters.save_keras_model(model, 'model')
    print("✓ Model converted successfully!")
    print("Files created in 'model' directory:")
    print("  - model.json")
    print("  - model.weights.bin")
except Exception as e:
    print(f"\nError converting with tensorflowjs: {e}")
    print("\nTrying alternative method...")
    
    # Alternative: Save as SavedModel then convert
    try:
        saved_model_dir = 'model/saved_model'
        os.makedirs(saved_model_dir, exist_ok=True)
        model.save(saved_model_dir, save_format='tf')
        print(f"Saved as SavedModel format in {saved_model_dir}")
        print("You can convert it manually using:")
        print(f"  tensorflowjs_converter --input_format=tf_saved_model {saved_model_dir} model")
    except Exception as e2:
        print(f"Alternative method also failed: {e2}")

print("\nDone!")

