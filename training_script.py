import os
import cv2
import numpy as np
import tensorflow as tf
# Use TensorFlow's Keras
keras = tf.keras
layers = tf.keras.layers
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import json
import shutil
import urllib.request

# MediaPipe model URL
HAND_LANDMARKER_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
HAND_LANDMARKER_MODEL_PATH = "hand_landmarker.task"

# Dataset path
DATASET_PATH = os.path.join('dataset', 'dataset')
MODEL_OUTPUT_DIR = 'model'
MODEL_PATH = os.path.join(MODEL_OUTPUT_DIR, 'model.json')

# Gesture label mapping (folder name -> GestureLabel enum value)
GESTURE_MAPPING = {
    'Call': 'Call',
    'Dislike': 'Dislike',
    'Fist': 'Fist',
    'Four': 'Four',
    'Like': 'Like',
    'Mute': 'Mute',
    'Grabbing': 'Grabbing',
    'Grip': 'Grip',
    'Ok': 'Ok',
    'ONE': 'One',
    'One': 'One',
    'Palm': 'Palm',
    'Peace': 'Peace',
    'Peace Inv': 'Peace Inv',
    'Rock': 'Rock',
    'Point': 'Point',
    'Pinkie': 'Pinkie',
    'Stop': 'Stop',
    'Stop Inv': 'Stop Inv',
    'Three': 'Three',
    'Three2': 'Three2',
    'Two Up': 'Two Up',
    'Two Up Inv': 'Two Up Inv',
    'Mid. Finger': 'Mid. Finger',
    'Three3': 'Three3',
    'Gun': 'Gun',
    'Thumb': 'Thumb',
    'Index': 'Index',
    'Thumb Index2': 'Thumb Index2',
    'Holy': 'Holy',
    'Timeout': 'Timeout',
    'Take Photo': 'Take Photo',
    'Xsign': 'Xsign',
    'Heart': 'Heart',
    'Heart2': 'Heart2',
    'Hi': 'Hi',
    'I Love You': 'I Love You',
    'Warn': 'Warn',
    'Today': 'Today'  # Custom label
}

# Expected gesture labels in order (matching constants.ts)
EXPECTED_LABELS = [
    'Hi', 'I Love You', 'Warn', 'Call', 'Dislike', 'Fist', 'Four', 'Like',
    'Mute', 'Grabbing', 'Grip', 'Ok', 'One', 'Palm', 'Peace', 'Peace Inv',
    'Rock', 'Point', 'Pinkie', 'Stop', 'Stop Inv', 'Three', 'Three2',
    'Two Up', 'Two Up Inv', 'Mid. Finger', 'Three3', 'Gun', 'Thumb',
    'Index', 'Thumb Index2', 'Holy', 'Timeout', 'Take Photo', 'Xsign',
    'Heart', 'Heart2'
]


def preprocess_landmarks(landmarks):
    """
    Preprocess landmarks exactly like the TypeScript version.
    Normalizes landmarks relative to wrist position.
    Returns 42 features (21 landmarks * 2 coordinates: x, y normalized)
    """
    if len(landmarks) < 21:
        return None
    
    wrist = landmarks[0]
    # Reference distance: distance from wrist to middle finger MCP (landmark 9)
    reference_dist = np.sqrt(
        (landmarks[9].x - wrist.x) ** 2 + 
        (landmarks[9].y - wrist.y) ** 2
    )
    
    if reference_dist == 0:
        reference_dist = 1
    
    # Normalize each landmark relative to wrist
    features = []
    for lm in landmarks:
        normalized_x = (lm.x - wrist.x) / reference_dist
        normalized_y = (lm.y - wrist.y) / reference_dist
        features.extend([normalized_x, normalized_y])
    
    return np.array(features)


def download_model_if_needed():
    """Download MediaPipe hand landmarker model if not present."""
    if not os.path.exists(HAND_LANDMARKER_MODEL_PATH):
        print(f"Downloading MediaPipe hand landmarker model...")
        try:
            urllib.request.urlretrieve(HAND_LANDMARKER_MODEL_URL, HAND_LANDMARKER_MODEL_PATH)
            print(f"Model downloaded successfully")
        except Exception as e:
            print(f"Failed to download model: {e}")
            return False
    return True


def extract_landmarks_from_image(image_path, detector=None):
    """
    Extract hand landmarks from an image using MediaPipe.
    Returns preprocessed features or None if no hand detected.
    """
    image = cv2.imread(image_path)
    if image is None:
        return None
    
    # Convert BGR to RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Use MediaPipe tasks API with downloaded model
    try:
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        from mediapipe import ImageFormat, Image
        
        # Create detector if not provided
        if detector is None:
            if not os.path.exists(HAND_LANDMARKER_MODEL_PATH):
                return None
            
            base_options = python.BaseOptions(model_asset_path=HAND_LANDMARKER_MODEL_PATH)
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                num_hands=1,
                min_hand_detection_confidence=0.3,  # Lower threshold
                min_hand_presence_confidence=0.3,
                min_tracking_confidence=0.3
            )
            detector = vision.HandLandmarker.create_from_options(options)
        
        # Create MediaPipe image - convert to uint8 if needed
        if image_rgb.dtype != np.uint8:
            image_rgb = (image_rgb * 255).astype(np.uint8)
        
        # Use mp.Image (from mediapipe import Image)
        mp_image = Image(image_format=ImageFormat.SRGB, data=image_rgb)
        detection_result = detector.detect(mp_image)
        
        if detection_result.hand_landmarks and len(detection_result.hand_landmarks) > 0:
            # Take the first hand
            hand_landmarks = detection_result.hand_landmarks[0]
            landmarks = []
            for lm in hand_landmarks:
                # Create a simple object with x, y, z attributes
                landmark_obj = type('Landmark', (), {
                    'x': lm.x,
                    'y': lm.y,
                    'z': lm.z
                })()
                landmarks.append(landmark_obj)
            
            return preprocess_landmarks(landmarks)
    except Exception as e:
        # Silent fail - return None
        pass
    
    return None


def load_dataset():
    """
    Load all images from dataset folders and extract landmarks.
    Returns X (features) and y (labels)
    """
    X = []
    y = []
    
    if not os.path.exists(DATASET_PATH):
        print(f"Dataset path not found: {DATASET_PATH}")
        return None, None
    
    # Download model if needed
    if not download_model_if_needed():
        print("Cannot proceed without MediaPipe model")
        return None, None
    
    # Create detector once for efficiency
    try:
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        
        base_options = python.BaseOptions(model_asset_path=HAND_LANDMARKER_MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )
        detector = vision.HandLandmarker.create_from_options(options)
    except Exception as e:
        print(f"Failed to create detector: {e}")
        return None, None
    
    # Get all gesture folders
    gesture_folders = [d for d in os.listdir(DATASET_PATH) 
                      if os.path.isdir(os.path.join(DATASET_PATH, d))]
    
    print(f"\nFound {len(gesture_folders)} gesture folders")
    print("=" * 60)
    
    for folder_name in sorted(gesture_folders):
        folder_path = os.path.join(DATASET_PATH, folder_name)
        
        # Map folder name to gesture label
        gesture_label = GESTURE_MAPPING.get(folder_name, folder_name)
        
        # Skip if not in expected labels (except custom ones like Today)
        if gesture_label not in EXPECTED_LABELS and gesture_label != 'Today':
            print(f"   Skipping '{folder_name}' (not in expected labels)")
            continue
        
        # Get all image files
        image_files = [f for f in os.listdir(folder_path) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.avif'))]
        
        if len(image_files) == 0:
            print(f"   No images found in '{folder_name}'")
            continue
        
        print(f"\nProcessing '{folder_name}' -> '{gesture_label}' ({len(image_files)} images)")
        
        extracted_count = 0
        for img_file in image_files:
            img_path = os.path.join(folder_path, img_file)
            features = extract_landmarks_from_image(img_path, detector)
            
            if features is not None:
                X.append(features)
                y.append(gesture_label)
                extracted_count += 1
        
        print(f"   Extracted {extracted_count}/{len(image_files)} samples")
    
    if len(X) == 0:
        print("\nNo valid samples extracted!")
        return None, None
    
    print("\n" + "=" * 60)
    print(f"Total samples extracted: {len(X)}")
    print(f"Unique gestures: {len(set(y))}")
    
    return np.array(X), np.array(y)


def create_model(input_dim, num_classes):
    """
    Create an improved neural network model for gesture classification.
    """
    model = keras.Sequential([
        layers.Dense(256, activation='relu', input_shape=(input_dim,)),
        layers.BatchNormalization(),
        layers.Dropout(0.4),
        layers.Dense(128, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(64, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.2),
        layers.Dense(32, activation='relu'),
        layers.Dropout(0.1),
        layers.Dense(num_classes, activation='softmax')
    ])
    
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )
    
    return model


def train_model():
    """
    Main training function.
    """
    print("\n" + "=" * 60)
    print("ISL Gesture Recognition Model Training")
    print("=" * 60)
    
    # Step 1: Load dataset
    print("\nStep 1: Loading dataset...")
    X, y = load_dataset()
    
    if X is None or len(X) == 0:
        print("\nFailed to load dataset. Please check your dataset folder.")
        return
    
    # Step 2: Encode labels
    print("\nStep 2: Encoding labels...")
    label_encoder = LabelEncoder()
    
    # Filter to only expected labels
    valid_indices = [i for i, label in enumerate(y) if label in EXPECTED_LABELS]
    X_filtered = X[valid_indices]
    y_filtered = y[valid_indices]
    
    if len(X_filtered) == 0:
        print("No samples match expected labels!")
        return
    
    # Fit encoder on expected labels only
    label_encoder.fit(EXPECTED_LABELS)
    y_encoded = label_encoder.transform(y_filtered)
    
    print(f"Encoded {len(y_encoded)} samples")
    print(f"Classes: {len(label_encoder.classes_)}")
    
    # Step 3: Split data
    print("\nStep 3: Splitting dataset...")
    X_train, X_test, y_train, y_test = train_test_split(
        X_filtered, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    print(f"Training samples: {len(X_train)}")
    print(f"Test samples: {len(X_test)}")
    
    # Step 4: Create model
    print("\nStep 4: Creating model...")
    num_classes = len(EXPECTED_LABELS)
    model = create_model(input_dim=X_train.shape[1], num_classes=num_classes)
    
    print(model.summary())
    
    # Step 5: Train model
    print("\nStep 5: Training model...")
    print("   This may take a few minutes...")
    
    early_stopping = keras.callbacks.EarlyStopping(
        monitor='val_loss',
        patience=15,
        restore_best_weights=True,
        verbose=1
    )
    
    reduce_lr = keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=5,
        min_lr=0.0001,
        verbose=1
    )
    
    history = model.fit(
        X_train, y_train,
        validation_data=(X_test, y_test),
        epochs=150,
        batch_size=16,
        callbacks=[early_stopping, reduce_lr],
        verbose=1
    )
    
    # Step 6: Evaluate
    print("\nStep 6: Evaluating model...")
    test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
    print(f"Test Accuracy: {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")
    print(f"Test Loss: {test_loss:.4f}")
    
    # Step 7: Save and Export model
    print("\nStep 7: Saving model...")
    
    # Create model directory
    os.makedirs(MODEL_OUTPUT_DIR, exist_ok=True)
    
    # Save model as Keras format first
    keras_model_path = os.path.join(MODEL_OUTPUT_DIR, 'model.h5')
    model.save(keras_model_path)
    print(f"Model saved as Keras format: {keras_model_path}")
    
    # Try to export to TensorFlow.js format
    try:
        print("\nAttempting to export to TensorFlow.js format...")
        import tensorflowjs as tfjs
        tfjs.converters.save_keras_model(model, MODEL_OUTPUT_DIR)
        print(f"Model exported to TensorFlow.js format: {MODEL_OUTPUT_DIR}")
    except Exception as e:
        print(f"Warning: Could not export to TensorFlow.js format: {e}")
        print("Model saved as Keras .h5 format. You can convert it later using:")
        print(f"  tensorflowjs_converter --input_format=keras {keras_model_path} {MODEL_OUTPUT_DIR}")
    
    # Save label mapping
    label_mapping = {
        'labels': EXPECTED_LABELS,
        'class_to_index': {label: int(idx) for idx, label in enumerate(EXPECTED_LABELS)}
    }
    
    with open(os.path.join(MODEL_OUTPUT_DIR, 'labels.json'), 'w') as f:
        json.dump(label_mapping, f, indent=2)
    
    print("Label mapping saved")
    
    print("\n" + "=" * 60)
    print("Training completed successfully!")
    print("=" * 60)
    print(f"\nModel files:")
    print(f"   - {MODEL_PATH}")
    print(f"   - {MODEL_OUTPUT_DIR}/model.weights.bin")
    print(f"   - {MODEL_OUTPUT_DIR}/labels.json")
    print("\nThe web app will now use the trained model instead of demo mode!")


if __name__ == '__main__':
    # Ensure dataset directory exists
    if not os.path.exists(DATASET_PATH):
        print(f"Dataset directory not found: {DATASET_PATH}")
        print("   Please create the dataset folder structure.")
        exit(1)
    
    train_model()
