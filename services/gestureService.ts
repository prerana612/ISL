
import * as tf from '@tensorflow/tfjs';
import { Landmark, GestureLabel } from '../types';
import { CONFIDENCE_THRESHOLD, GESTURE_LABELS, ROLLING_AVERAGE_WINDOW } from '../constants';

class GestureService {
  private model: tf.LayersModel | null = null;
  public isDemoMode: boolean = true;
  
  private labelScores: Record<string, number> = {};
  private readonly alpha = 2 / (ROLLING_AVERAGE_WINDOW + 1);

  async loadModel(path: string) {
    try {
      const response = await fetch(path, { method: 'HEAD' });
      if (response.ok) {
        this.model = await tf.loadLayersModel(path);
        this.isDemoMode = false;
        console.log('TF.js Full ISL Model Loaded (37 Classes).');
      } else {
        throw new Error('Model file not found');
      }
    } catch (error) {
      this.isDemoMode = true;
      console.warn('Custom model not found. Using Heuristic Demo Mode.');
    }
  }

  private preprocessLandmarks(landmarks: Landmark[]): number[] {
    const wrist = landmarks[0];
    const referenceDist = Math.sqrt(
      Math.pow(landmarks[9].x - wrist.x, 2) + 
      Math.pow(landmarks[9].y - wrist.y, 2)
    ) || 1;

    return landmarks.flatMap(lm => [
      (lm.x - wrist.x) / referenceDist,
      (lm.y - wrist.y) / referenceDist
    ]);
  }

  /**
   * Handles gestures that require two hands (e.g., Xsign, Heart, Holy, Timeout, Take Photo)
   */
  public detectMultiHandGesture(hands: any[][]): { word: GestureLabel; confidence: number } {
    if (hands.length < 2) return { word: GestureLabel.NONE, confidence: 0 };
    
    const h1 = hands[0];
    const h2 = hands[1];
    
    // Calculate distances between key points
    const wristDist = Math.sqrt(
      Math.pow(h1[0].x - h2[0].x, 2) + 
      Math.pow(h1[0].y - h2[0].y, 2)
    );
    
    const h1Wrist = h1[0];
    const h2Wrist = h2[0];
    const h1Middle = h1[12];
    const h2Middle = h2[12];
    
    // Check for "Heart" - both hands form heart shape
    // Thumb and index tips are close together on each hand, hands are close
    const h1IndexTip = h1[8];
    const h1ThumbTip = h1[4];
    const h2IndexTip = h2[8];
    const h2ThumbTip = h2[4];
    
    const h1HeartDist = Math.sqrt(
      Math.pow(h1IndexTip.x - h1ThumbTip.x, 2) + 
      Math.pow(h1IndexTip.y - h1ThumbTip.y, 2)
    );
    const h2HeartDist = Math.sqrt(
      Math.pow(h2IndexTip.x - h2ThumbTip.x, 2) + 
      Math.pow(h2IndexTip.y - h2ThumbTip.y, 2)
    );
    
    // Heart: thumbs and index fingers form heart shape, hands close together
    if (h1HeartDist < 0.2 && h2HeartDist < 0.2 && wristDist < 0.35) {
      // Check if hands are positioned to form heart (thumbs pointing toward each other)
      const thumbsClose = Math.sqrt(
        Math.pow(h1ThumbTip.x - h2ThumbTip.x, 2) + 
        Math.pow(h1ThumbTip.y - h2ThumbTip.y, 2)
      ) < 0.3;
      if (thumbsClose) {
        return { word: GestureLabel.HEART, confidence: 0.88 };
      }
    }
    
    // Check for "Timeout" - T shape: one hand vertical (palm), one horizontal (across)
    const h1Vertical = Math.abs(h1Wrist.y - h1Middle.y) > Math.abs(h1Wrist.x - h1Middle.x) * 1.5;
    const h2Vertical = Math.abs(h2Wrist.y - h2Middle.y) > Math.abs(h2Wrist.x - h2Middle.x) * 1.5;
    
    if (h1Vertical !== h2Vertical && wristDist < 0.5) {
      // One hand is vertical, one is horizontal - T shape
      return { word: GestureLabel.TIMEOUT, confidence: 0.85 };
    }
    
    // Check for "Xsign" - hands cross each other (wrists cross or hands overlap)
    const handsOverlap = Math.abs(h1Wrist.x - h2Wrist.x) < 0.25 && 
                        Math.abs(h1Wrist.y - h2Wrist.y) < 0.15;
    const handsCross = (h1Wrist.x < h2Wrist.x && h1Middle.x > h2Middle.x) ||
                      (h1Wrist.x > h2Wrist.x && h1Middle.x < h2Middle.x);
    
    if (handsOverlap || (handsCross && wristDist < 0.3)) {
      return { word: GestureLabel.XSIGN, confidence: 0.90 };
    }
    
    // Check for "Take Photo" - both hands form square frame
    // Both hands have thumb and index extended forming L-shapes, creating a frame
    const h1ThumbExtended = h1[4].y < h1[3].y;
    const h1IndexExtended = h1[8].y < h1[6].y;
    const h2ThumbExtended = h2[4].y < h2[3].y;
    const h2IndexExtended = h2[8].y < h2[6].y;
    
    if (h1ThumbExtended && h1IndexExtended && h2ThumbExtended && h2IndexExtended) {
      // Check if hands form a frame (opposite corners)
      const frameDist = Math.sqrt(
        Math.pow(h1IndexTip.x - h2IndexTip.x, 2) + 
        Math.pow(h1IndexTip.y - h2IndexTip.y, 2)
      );
      if (frameDist > 0.2 && frameDist < 0.6 && wristDist > 0.3) {
        return { word: GestureLabel.TAKE_PHOTO, confidence: 0.85 };
      }
    }
    
    // Simple heuristic for "Holy" (Praying hands) - hands are very close, palms together
    if (wristDist < 0.12 && Math.abs(h1Wrist.y - h2Wrist.y) < 0.05) {
      return { word: GestureLabel.HOLY, confidence: 0.95 };
    }

    return { word: GestureLabel.NONE, confidence: 0 };
  }

  private heuristicClassify(landmarks: any[]): { word: GestureLabel; confidence: number } {
    const isExtended = (tipIdx: number, baseIdx: number) => landmarks[tipIdx].y < landmarks[baseIdx].y;
    const isBent = (tipIdx: number, pipIdx: number) => landmarks[tipIdx].y > landmarks[pipIdx].y;
    const isExtendedUp = (tipIdx: number, baseIdx: number) => landmarks[tipIdx].y < landmarks[baseIdx].y - 0.02;
    
    const index = isExtended(8, 6);
    const middle = isExtended(12, 10);
    const ring = isExtended(16, 14);
    const pinky = isExtended(20, 18);
    const thumb = isExtended(4, 3);
    const thumbUp = landmarks[4].y < landmarks[3].y - 0.05; // Thumb clearly pointing up
    const thumbDown = landmarks[4].y > landmarks[3].y + 0.05; // Thumb clearly pointing down
    
    const indexBent = isBent(8, 6);
    const middleBent = isBent(12, 10);
    const ringBent = isBent(16, 14);
    const pinkyBent = isBent(20, 18);

    // Call - thumb and pinky extended (phone gesture)
    if (thumb && pinky && !index && !middle && !ring) {
      return { word: GestureLabel.CALL, confidence: 0.90 };
    }
    
    // Thumbs up (Like) - thumb extended up, other fingers closed
    if (thumbUp && !index && !middle && !ring && !pinky) {
      return { word: GestureLabel.LIKE, confidence: 0.90 };
    }
    
    // Thumbs down (Dislike) - thumb pointing down, other fingers closed
    if (thumbDown && !index && !middle && !ring && !pinky) {
      return { word: GestureLabel.DISLIKE, confidence: 0.88 };
    }
    
    // Four - all 4 fingers extended (index, middle, ring, pinky)
    if (index && middle && ring && pinky && !thumb) {
      return { word: GestureLabel.FOUR, confidence: 0.92 };
    }
    
    // All fingers extended (including thumb) - Hi/Palm
    if (index && middle && ring && pinky && thumb) {
      return { word: GestureLabel.HI, confidence: 0.95 };
    }
    
    // I Love You - index and pinky extended, middle and ring bent
    if (index && pinky && !middle && !ring) return { word: GestureLabel.I_LOVE_YOU, confidence: 0.98 };
    
    // One - only index extended
    if (index && !middle && !ring && !pinky) return { word: GestureLabel.ONE, confidence: 0.90 };
    
    // Peace - index and middle extended, others bent
    if (index && middle && !ring && !pinky) return { word: GestureLabel.PEACE, confidence: 0.88 };
    
    // Three - index, middle, ring extended
    if (index && middle && ring && !pinky) return { word: GestureLabel.THREE, confidence: 0.85 };
    
    // OK sign - thumb and index form circle
    const thumbIndexDist = Math.sqrt(
      Math.pow(landmarks[4].x - landmarks[8].x, 2) + 
      Math.pow(landmarks[4].y - landmarks[8].y, 2)
    );
    if (thumbIndexDist < 0.05 && !middle && !ring && !pinky) {
      return { word: GestureLabel.OK, confidence: 0.90 };
    }
    
    // Point - only index extended, others bent
    if (index && middleBent && ringBent && pinkyBent) return { word: GestureLabel.POINT, confidence: 0.85 };
    
    // Gun - index and middle extended like a gun
    if (index && middle && ringBent && pinkyBent && !thumb) return { word: GestureLabel.GUN, confidence: 0.88 };
    
    // Take Photo - square frame gesture (thumb and index form L-shape, other fingers extended)
    const thumbIndexAngle = Math.abs(landmarks[4].x - landmarks[8].x) > 0.1 && 
                            Math.abs(landmarks[4].y - landmarks[8].y) > 0.1;
    if (thumb && index && middle && ring && pinky && thumbIndexAngle) {
      return { word: GestureLabel.TAKE_PHOTO, confidence: 0.85 };
    }

    return { word: GestureLabel.NONE, confidence: 0 };
  }

  async classify(landmarks: Landmark[]): Promise<{ word: GestureLabel; confidence: number }> {
    if (this.isDemoMode || !this.model) {
      return this.heuristicClassify(landmarks);
    }

    try {
      const inputData = this.preprocessLandmarks(landmarks);
      const inputTensor = tf.tensor2d([inputData]);
      const prediction = this.model.predict(inputTensor) as tf.Tensor;
      const scores = await prediction.data();
      
      const scoresArray = Array.from(scores) as number[];
      const maxScore = Math.max(...scoresArray);
      const maxIndex = scoresArray.indexOf(maxScore);

      inputTensor.dispose();
      prediction.dispose();

      if (maxScore > CONFIDENCE_THRESHOLD) {
        return { 
          word: GESTURE_LABELS[maxIndex] || GestureLabel.NONE, 
          confidence: maxScore 
        };
      }
    } catch (e) {
      console.error("Inference error:", e);
    }

    return { word: GestureLabel.NONE, confidence: 0 };
  }

  getSmoothedWord(newWord: GestureLabel): GestureLabel {
    const labelsToUpdate = [...GESTURE_LABELS, GestureLabel.NONE];

    labelsToUpdate.forEach(label => {
      const currentScore = this.labelScores[label] || 0;
      const observation = (label === newWord) ? 1 : 0;
      this.labelScores[label] = (this.alpha * observation) + (1 - this.alpha) * currentScore;
    });

    let bestLabel = GestureLabel.NONE;
    let maxScore = -1;

    labelsToUpdate.forEach(label => {
      const score = this.labelScores[label];
      if (score > maxScore) {
        maxScore = score;
        bestLabel = label;
      }
    });

    return maxScore > 0.25 ? bestLabel : GestureLabel.NONE;
  }
}

export const gestureService = new GestureService();
