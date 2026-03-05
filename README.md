# PQC Encryption

To start, first build the image

```bash
docker build -t pqc-encryption .
```

Then, create an empty directory and then use the command:

```bash
docker run --rm -v $pwd:/app -it docker.io/library/pqc-encryption
```