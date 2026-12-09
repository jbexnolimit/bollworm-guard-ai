# Bollworm Guard AI Documentation Index

This directory contains beginner-friendly documentation, technical instructions,
test results, and development planning for the Bollworm Guard AI project.

## Documentation files

- [DOCUMENTATION.md](DOCUMENTATION.md)
  Beginner-friendly explanation of the project, its components, and how the system works.

- [OPERATIONS-GUIDE.md](OPERATIONS-GUIDE.md)
  Technical reference for environment setup, dependencies, dataset configuration,
  training commands, inference, alert simulation, evaluation, and troubleshooting.

- [TEST-RESULTS.md](TEST-RESULTS.md)
  Recorded model metrics, testing procedures, observations, and known limitations.

- [MVP-ROADMAP.md](MVP-ROADMAP.md)
  Development priorities, planned features, and future improvements.

## Important notes

- Corrected baseline training and held-out test-set evaluation are complete.
- The hard-negative experiment is complete, with validation and held-out test results recorded separately in the test-results document.
- Fine-tuning from the corrected baseline is a separate run and must be evaluated after it finishes.
- Video-based detection and software alerting have been tested; alert reliability still needs further validation.
- Arduino serial communication and timer triggering have passed initial tests.
- Live-camera alerting is disabled or unverified; pump operation and end-to-end hardware testing remain pending.
- Model predictions can include false positives and missed detections.
- Dataset evaluation metrics do not guarantee equivalent performance in real cornfields.
- Preserve the original dataset's attribution and applicable license requirements.
