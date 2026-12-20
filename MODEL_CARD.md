# Model card

Inference uses Megvii YOLOX-Tiny ONNX, the 416-pixel COCO release, with class-specific nonmaximum suppression. It uses the original BGR pixel scale. It retains person, motorcycle, bicycle, car, truck and bus. Rider is an overlap heuristic, not a learned class. Auto-rickshaws are outside the taxonomy. ByteTrack runs separately per class. Confidence is a model score, not an event probability.

The model is optional for simulation. Check the official release and licence before downloading it with the supplied verifier. No custom training or dataset redistribution. The default ONNX Runtime wheel runs CPU inference. If the active runtime provides CUDA or DirectML, the program requests it ahead of CPU and reports the provider. GPU packages and driver compatibility have not been tested here.

## Training gate

No permitted labelled frames are available. No training time estimate or GPU identification is defensible. Before training, inventory the target PC, measure a short epoch on authorized tuning clips and multiply by the planned epoch budget. If CPU-only, benchmark frozen-backbone training first. Offloading needs explicit approval. Keep a locked test day and remove near-duplicate scenes across splits. Measure per-class precision and recall at the configured confidence, AP at IoU 0.5 and a confusion matrix on the pretrained baseline. With permission and sufficient examples, add annotated rider, pedestrian and auto-rickshaw classes. Evaluate small variants with fixed seeds, training-only weather augmentation, validation early stopping and end-to-end timing. Select on validation data before opening test results.

Provisional comparisons after baseline collection: seek improved per-class recall without materially lower precision or AP, no more missed hidden conflicts than the simple rule, fewer false alarms per hour and positive latency-adjusted median lead. Require confidence intervals and field engineering review before setting numerical release criteria.
