# PQC Encryption

To start, first build the image

```bash
docker build -t pqc-encryption .
```

Then, create an empty directory and then use the command:

```bash
docker run --rm -v $pwd:/app/data -it docker.io/library/pqc-encryption
```

or if you're using zsh or cmd:

```zsh
docker run --rm -v `pwd`:/app/data -it docker.io/library/pqc-encryption
```

or you can just use

```bash
docker run --rm -v $pwd:/app/data -it ghcr.io/ninja77030801/pqc-encryption:[archetype]
```

(Last method highly recommended - it would save you time, but if you don't trust me, build the image yourself :P)