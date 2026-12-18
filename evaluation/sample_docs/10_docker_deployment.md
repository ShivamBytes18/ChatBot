# Docker Deployment Basics

Docker packages an application and its dependencies into an image that runs the same way on any machine with a container runtime. This removes the classic problem of software working on one computer but failing on another.

## Images and containers

An image is a read-only template built from a series of layers. A container is a running instance of an image with its own isolated filesystem, network and process space. Images are built from a Dockerfile, a text file listing instructions. The FROM instruction selects a base image such as python:3.12-slim, COPY adds files, RUN executes commands at build time, EXPOSE documents a port and CMD defines the default process.

## Layer caching

Docker caches each layer and rebuilds only the layers after the first change. To benefit, copy the requirements file and install dependencies before copying the rest of the source code. Then editing a Python file does not trigger a fresh pip install. A .dockerignore file keeps the virtual environment, git history and secrets out of the build context.

## Data persistence with volumes

Files written inside a container disappear when the container is removed. To keep a vector database or uploaded files, mount a volume, for example mapping a named volume to the chroma_db directory. Volumes are managed by Docker and survive container replacement, while bind mounts map a specific host folder into the container.

## Docker Compose

Docker Compose describes several services in a single docker-compose.yml file. A chatbot stack can define a web service for Streamlit and a mysql service, connected on a private network. The depends_on option controls start order, and a health check lets the web service wait until MySQL accepts connections. Environment variables and secrets are passed through an env_file entry rather than baked into the image.

## Networking and ports

Port mapping connects a host port to a container port, so mapping 8501:8501 makes the Streamlit server reachable at localhost on port 8501. Containers on the same Compose network reach each other by service name, so the application connects to the database host called mysql, not localhost. Setting the server address to 0.0.0.0 inside the container is necessary for it to accept external connections.

## Production notes

Run the container as a non-root user, pin base image versions, scan images for vulnerabilities, and send logs to standard output so the platform can collect them.
