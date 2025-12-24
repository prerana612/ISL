# Improving Gesture Recognition Accuracy

## Current Status
- **Model Accuracy**: 84.62% (trained model available at `model/model.h5`)
- **Current Mode**: Heuristic/Demo Mode (ML model not loaded due to conversion issues)
- **Confidence Threshold**: 0.50 (50%)
- **Smoothing Window**: 12 frames

## 🎯 Priority Actions (Most Important First)

### 1. **Use the Trained ML Model** (BEST OPTION - 84.62% accuracy)

The trained model is much more accurate than heuristic detection. Convert it to TensorFlow.js:

#### Option A: Online Converter (Easiest)
1. Go to https://convertmodel.com/
2. Upload `model/model.h5`
3. Download the converted files
4. Extract to `public/model/` directory
5. Restart the app - it will automatically use the ML model!

#### Option B: Separate Python Environment
```bash
# Create new environment (without MediaPipe)
python -m venv conversion_env
conversion_env\Scripts\activate

# Install only conversion tools
pip install tensorflowjs tensorflow>=2.16.0

# Convert
python convert_keras_direct.py

# Copy files to public/model/
deactivate
```

### 2. **Improve Training Data** (For Better Model Accuracy)

Add more training images to improve the model:

```bash
# Add more images to dataset/dataset/[GestureName]/
# For example:
dataset/dataset/Call/call5.png
dataset/dataset/Call/call6.png
# etc.

# Then retrain:
python training_script.py
```

**Tips for better training data:**
- Use diverse lighting conditions
- Include different hand sizes/angles
- Add 10-20 images per gesture minimum
- Ensure consistent gesture positioning

### 3. **Adjust Recognition Thresholds**

Edit `constants.ts` to fine-tune sensitivity:

```typescript
// For more strict recognition (fewer false positives)
export const CONFIDENCE_THRESHOLD = 0.65; // Increase from 0.50

// For more responsive detection (faster updates)
export const ROLLING_AVERAGE_WINDOW = 8; // Decrease from 12

// In gestureService.ts, line 266:
return maxScore > 0.30 ? bestLabel : GestureLabel.NONE; // Increase from 0.25
```

**Recommended Settings:**
- **Strict (fewer mistakes)**: Threshold 0.65, Window 10, Smoothing 0.35
- **Balanced**: Threshold 0.50, Window 12, Smoothing 0.30 (current)
- **Sensitive (catches more)**: Threshold 0.40, Window 8, Smoothing 0.25

### 4. **Environmental Setup** (Critical for Accuracy)

**Lighting:**
- ✅ Use bright, even lighting
- ✅ Avoid shadows on hands
- ✅ Face light source (not backlit)
- ❌ Avoid direct sunlight or harsh shadows

**Camera Position:**
- ✅ Place camera at eye level or slightly above
- ✅ Keep hands 1-2 feet from camera
- ✅ Ensure full hand is visible in frame
- ✅ Use good quality webcam (720p minimum)

**Hand Position:**
- ✅ Keep hands steady for 1-2 seconds
- ✅ Make gestures clearly and fully
- ✅ Avoid rapid movements
- ✅ Ensure all fingers are visible

### 5. **Fine-tune Heuristic Detection** (If staying in demo mode)

Edit `services/gestureService.ts` to improve specific gestures:

- Adjust distance thresholds (currently 0.05, 0.2, etc.)
- Add more validation checks
- Improve gesture ordering (most specific first)

### 6. **Retrain with Better Architecture**

Edit `training_script.py` to improve model:

```python
# Increase model complexity
model.add(layers.Dense(512, activation='relu'))  # Add more neurons
model.add(layers.Dense(256, activation='relu'))
# ... existing layers

# Increase training
epochs = 200  # More epochs
batch_size = 8  # Smaller batches for better learning
```

## 📊 Quick Accuracy Checklist

- [ ] Convert trained model to TensorFlow.js (use online converter)
- [ ] Ensure good lighting (bright, even, no shadows)
- [ ] Position camera correctly (eye level, 1-2 feet distance)
- [ ] Make gestures clearly and hold for 1-2 seconds
- [ ] Add more training images (10-20 per gesture)
- [ ] Adjust confidence threshold if needed
- [ ] Retrain model with more data

## 🔧 Troubleshooting

**Problem**: Gestures not recognized
- **Solution**: Lower confidence threshold to 0.40, increase smoothing window to 15

**Problem**: Too many false positives
- **Solution**: Increase confidence threshold to 0.65, decrease smoothing window to 8

**Problem**: Slow recognition
- **Solution**: Decrease rolling average window to 8, lower smoothing threshold to 0.25

**Problem**: Model not loading
- **Solution**: Check browser console, ensure `public/model/model.json` exists, check file paths

## 📈 Expected Accuracy

- **Heuristic Mode**: ~60-70% (current)
- **ML Model (current)**: 84.62%
- **ML Model (with more data)**: 90-95% possible
- **ML Model (optimized)**: 95%+ possible

## Next Steps

1. **Immediate**: Convert model using online converter (5 minutes)
2. **Short-term**: Add 50-100 more training images, retrain
3. **Long-term**: Collect diverse dataset, optimize architecture

