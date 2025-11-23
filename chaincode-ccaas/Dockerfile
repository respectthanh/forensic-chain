FROM golang:1.21-alpine AS builder

WORKDIR /app
COPY ../chaincode/go.mod ../chaincode/go.sum ./
RUN go mod download

COPY ../chaincode/*.go ./
RUN go build -o forensic_chain .

FROM alpine:latest
RUN apk --no-cache add ca-certificates
WORKDIR /root/
COPY --from=builder /app/forensic_chain .

EXPOSE 9999
CMD ["./forensic_chain", "-peer.address=0.0.0.0:9999"]
