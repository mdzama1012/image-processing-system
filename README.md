# Lambda Image Processor

A Python AWS Lambda function that processes uploaded JPEG and PNG images.

It creates:

- A metadata-cleaned JPEG
- An AVIF image
- A WebP image
- Square JPEG, AVIF, and WebP thumbnails at 150 px, 300 px, and 600 px

![Image Processing Result](public/image-processing-result.png)

## Build the Lambda layer:

The build script creates dist/pillow-layer.zip:

```bash
source build.sh
```

In AWS:

- Create a Lambda layer named pillow-layer.
- Upload dist/pillow-layer.zip.
- Select the Python 3.15 runtime.
- Add the layer to the image processor Lambda function.

## Processed Files Structure:

```txt
GENERATED-SHA256/
├── image.jpg
├── image.avif
├── image.webp
└── thumbnails/
    ├── 150/
    │   ├── image.jpg
    │   ├── image.avif
    │   └── image.webp
    ├── 300/
    │   ├── image.jpg
    │   ├── image.avif
    │   └── image.webp
    └── 600/
        ├── image.jpg
        ├── image.avif
        └── image.webp
```

Thanks, and happy coding!
