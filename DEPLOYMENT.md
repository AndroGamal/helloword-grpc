# Deploying the C++ gRPC server

The Dockerfile builds only `grpc_hello_server`. The Drogon HTTP app is optional
and is disabled for this image.

## Build and inspect the image

From the repository root:

```sh
docker build -t hello-grpc .
```

The image build runs `ldd` against the server and fails if a shared library is
missing. The runtime packages are resolved from Ubuntu 24.04 repositories;
their dependencies provide the remaining gRPC, Protobuf, and system libraries.

## Verify the server locally

The server reads `PORT` (default `8080`), binds to `0.0.0.0`, enables the
standard gRPC health service, and handles `SIGTERM`/`SIGINT` by gracefully
shutting down.

In another terminal, call `SayHello` inside the container:

```sh
docker run -d --name hello-grpc -p 8080:8080 hello-grpc
cd client
python -m pip install grpcio protobuf grpcio-health-checking
python -c "import grpc, hello_pb2, hello_pb2_grpc; c=grpc.insecure_channel('127.0.0.1:8080'); print(hello_pb2_grpc.GreeterStub(c).SayHello(hello_pb2.HelloRequest(name='World'), timeout=5).message); c.close()"
python -c "import grpc; from grpc_health.v1 import health_pb2, health_pb2_grpc; c=grpc.insecure_channel('127.0.0.1:8080'); r=health_pb2_grpc.HealthStub(c).Check(health_pb2.HealthCheckRequest(service=''), timeout=5); print('health status:', health_pb2.HealthCheckResponse.ServingStatus.Name(r.status)); c.close()"
docker stop hello-grpc
docker rm hello-grpc
```

Expected output includes `Hello World!` and `health status: SERVING`. The
`docker stop` command sends `SIGTERM`; the container logs should show the server
stopping.

## Configure a public deployment

Configure the platform to:

1. Build from the repository root using this `Dockerfile`.
2. Route to the container port supplied in `PORT` (the default is `8080`).
3. Terminate public TLS at the platform gateway and forward HTTP/2 gRPC traffic
   to the server. TLS is intentionally not enabled inside this application.

Docker/image support and HTTPS alone do not prove that a platform supports
native gRPC. Its public gateway must accept HTTP/2 `POST` requests with an
`application/grpc` content type, preserve gRPC trailers, and forward HTTP/2 to
the container (or explicitly support h2c upstreams). Confirm these requirements
with the hosting provider. If the gateway only proxies ordinary HTTP, this
server cannot be reached through it as native gRPC; adding Envoy inside the
container does not fix a gateway that rejects HTTP/2 gRPC before forwarding.

## Deploy on SnapDeploy

Connect this GitHub repository in SnapDeploy and deploy it using the root
`Dockerfile`. The image builds only `grpc_hello_server`; no Docker Compose file
or Drogon installation is needed. SnapDeploy builds repository Dockerfiles for
ARM64, which is supported by the Ubuntu base images and packages used here.
The image exposes port `8080`, and the server reads the platform-provided
`PORT` value and binds to `0.0.0.0`.

SnapDeploy's [Docker hosting guide](https://snapdeploy.dev/docker-hosting)
documents root Dockerfiles, ARM64 builds, and routing to the declared container
port. Its public docs do not specify native gRPC ingress or a gRPC-aware health
check. Before relying on the public endpoint, confirm with SnapDeploy that its
gateway forwards HTTP/2 gRPC (`application/grpc` and trailers) and that its
health check supports gRPC. A generic HTTP `GET /` health check cannot verify
this server; a successful image build alone does not establish that public RPC
calls will work.

After deployment, use the public hostname and TLS port for the Python client:

```powershell
python -m pip install grpcio protobuf
$env:GRPC_SERVER_ADDRESS = "your-service.containers.snapdeploy.app:443"
$env:GRPC_USE_TLS = "true"
python client\client.py
```

Do not include `https://`. The Python client uses TLS when `GRPC_USE_TLS` is
`true`; locally it defaults to `127.0.0.1:8080` without TLS. It enforces
connection and RPC timeouts and reports gRPC errors.

## Build the gRPC target without Drogon

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_DROGON_APP=OFF
cmake --build build --target grpc_hello_server -j2
```
