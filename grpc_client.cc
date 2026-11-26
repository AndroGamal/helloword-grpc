
#include <grpcpp/grpcpp.h>
#include "hello.grpc.pb.h"

#include <chrono>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>

int main() {
    const char* configuredAddress = std::getenv("GRPC_SERVER_ADDRESS");
    const std::string serverAddress =
        configuredAddress == nullptr ? "127.0.0.1:8080" : configuredAddress;

    auto channel = grpc::CreateChannel(
        serverAddress,
        grpc::InsecureChannelCredentials()
    );

    auto stub = hello::Greeter::NewStub(channel);

    hello::HelloRequest request;
    request.set_name("World");

    hello::HelloReply reply;
    grpc::ClientContext context;
    context.set_deadline(
        std::chrono::system_clock::now() + std::chrono::seconds(5)
    );

    grpc::Status status =
        stub->SayHello(&context, request, &reply);

    if (!status.ok()) {
        std::cerr << "gRPC error: "
                  << status.error_code() << ": "
                  << status.error_message() << '\n';
        return 1;
    }

    std::cout << reply.message() << '\n';
    return 0;
}
