# NAZAR References and Data Attribution

This document records the principal external datasets, model/software documentation, and framework references relevant to the prototype. Consult the linked source and its current terms before downloading, redistributing, or deploying any data or model.

## Datasets

### UVH-26

- Project dataset: [UVH-26 on Hugging Face](https://huggingface.co/datasets/iisc-aim/UVH-26)
- Technical report: [The Urban Vision Hackathon Dataset and Models (arXiv:2511.02563)](https://arxiv.org/abs/2511.02563)
- Dataset licence stated by the dataset card: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- NAZAR use: the full official training split (21,349 images) was used for the seven-class vehicle detector; the official validation split (5,297 images) was used for evaluation. The dataset contains 26,646 images across its official train and validation splits.
- Attribution: cite the UVH-26 dataset and its technical report when reusing the dataset or derived results. Preserve any attribution and notice requirements that apply to the downloaded version.

### India Driving Dataset (IDD)

- Official dataset portal: [India Driving Dataset](https://idd.insaan.iiit.ac.in/)
- NAZAR use: an IDD pedestrian-detection pilot using the `person` category. The `rider`, `bicycle`, and `motorcycle` categories must not be silently treated as the pedestrian class.
- Access and use: the IDD portal's terms/EULA govern use. The project records an academic/non-commercial restriction; commercial use or redistribution requires checking the current official terms and obtaining any required permission from IIIT Hyderabad.
- Do not include IDD images, annotations, or derived weights in a public archive unless the applicable terms expressly permit that redistribution.

### COCO

- Dataset/project site: [COCO](https://cocodataset.org/)
- NAZAR use: standard COCO detector mode.
- Review the applicable dataset and model terms for the exact assets and package versions used.

## Software and framework references

- [Ultralytics documentation](https://docs.ultralytics.com/)
- [Ultralytics licensing](https://www.ultralytics.com/license)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [OpenCV documentation](https://docs.opencv.org/)
- [PyMongo documentation](https://pymongo.readthedocs.io/)
- [React documentation](https://react.dev/)
- [Vite documentation](https://vite.dev/)

## Licensing and redistribution cautions

- A dataset being publicly accessible does not automatically mean that its contents or derived model weights may be redistributed without conditions.
- UVH-26 attribution requirements should be retained when using the CC BY 4.0 dataset.
- Confirm the current IDD EULA and obtain permission for any use outside its permitted scope, especially commercial use or redistribution of IDD-derived artifacts.
- Ultralytics licensing may affect distribution and network deployment. Review the current AGPL-3.0 and Enterprise licensing terms for the intended deployment model; this README is not legal advice.
- Keep original dataset archives, private footage, credentials, and unapproved model artifacts out of public Git history.

See the root [README](../README.md) for the model-training summary, checkpoint availability, and current prototype limitations.
