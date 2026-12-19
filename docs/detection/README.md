# Detection and image processing

## Setup
    pip install -r requirements-detection.txt

## Train and evaluate (Google Colab only)
1. Open `notebooks/hieroglyph_training.ipynb`, select a GPU and run from the top **up to the "Translation module" heading**.
2. Everything is saved to Google Drive: `MyDrive/museum360_hieroglyph_v2/`.
3. A new folder is used so checkpoints from the older split cannot contaminate the test set.
   If you change the split settings, delete `train/` in that folder first.

## Retrieve the model
Download `best.pt` and `class_map.json` from that Drive folder into `models/hieroglyph/` (git-ignored).
To share with the team, share the Drive folder; do not commit the weights.

## Use
    python -m museum360.hieroglyph.detection photo.jpg --draw out.jpg --conf 0.25 --enhance none

Use the threshold and enhancement that the evaluation report supports.

    from museum360.hieroglyph.detection import detect
    result = detect("photo.jpg", "models/hieroglyph/best.pt")   # path, bytes or BGR array

Load the YOLO model once and pass the object when processing many images. The browser
uses the same local detector and verifies embedded model labels against class_map.json.
The notebook contains its original self-contained training snapshot; its training cells
were preserved. Local image processing now uses a bounded, EXIF-aware PIL decoder.
The default runtime threshold 0.25 and no enhancement are provisional, not evaluated.
Use the validation-supported values after real evaluation.
A checkpoint must be obtained from the team; no training is performed at local startup.

## Output (format illustration, not a real prediction)
    {"detections": [{"code": "A1", "confidence": 0.95, "box": [100, 50, 180, 130]}],
     "image_width": 1024, "image_height": 768}

Boxes are pixels of the upright image (phone rotation applied). `cartouche` and `unknown`
can appear as codes. A real example from your model is saved as `example_output.json` / `.jpg`.

## Licences
Thoth-Sphinx data: CC BY-NC 4.0 (non-commercial). Ultralytics: AGPL-3.0.
