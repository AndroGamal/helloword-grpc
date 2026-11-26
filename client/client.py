import os
import sys

import grpc
import hello_pb2
import hello_pb2_grpc


SERVER_ADDRESS = os.environ.get("GRPC_SERVER_ADDRESS", "127.0.0.1:8080")
USE_TLS = os.environ.get("GRPC_USE_TLS", "").strip().lower() in {"1", "true"}
CONNECTION_TIMEOUT_SECONDS = 10
RPC_TIMEOUT_SECONDS = 10


def main():
    if not SERVER_ADDRESS:
        print(
            "Set GRPC_SERVER_ADDRESS to your gRPC host and port "
            "(for example, service.example:443).",
            file=sys.stderr,
        )
        return 2

    if USE_TLS:
        channel = grpc.secure_channel(
            SERVER_ADDRESS, grpc.ssl_channel_credentials()
        )
    else:
        channel = grpc.insecure_channel(SERVER_ADDRESS)

    with channel:
        try:
            grpc.channel_ready_future(channel).result(
                timeout=CONNECTION_TIMEOUT_SECONDS
            )
            client = hello_pb2_grpc.GreeterStub(channel)
            response = client.SayHello(
                hello_pb2.HelloRequest(name="World"),
                timeout=RPC_TIMEOUT_SECONDS,
            )
        except grpc.FutureTimeoutError:
            print(
                f"Connection timed out after {CONNECTION_TIMEOUT_SECONDS}s: "
                f"{SERVER_ADDRESS}",
                file=sys.stderr,
            )
            return 1
        except grpc.RpcError as error:
            print(
                f"gRPC call failed: code={error.code()} "
                f"details={error.details()}",
                file=sys.stderr,
            )
            print(f"Debug: {error.debug_error_string()}", file=sys.stderr)
            return 1

    print("Server response:", response.message)
    return 0


if __name__ == "__main__":
    # raise SystemExit(main())
    SystemExit(main())