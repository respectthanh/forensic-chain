# Dockerfile nằm tại ~/forensic-chain/Dockerfile
FROM golang:1.23-alpine AS builder

WORKDIR /app

# Copy toàn bộ thư mục chaincode vào trong image
COPY chaincode/ ./chaincode/

# Di chuyển vào thư mục chaincode để build
WORKDIR /app/chaincode

# Nếu chưa có go.mod thì khởi tạo (dòng này để phòng hờ)
# RUN go mod init forensic || true
# RUN go mod tidy

# Build binary
RUN go build -o chaincode -v .

# --- Production Stage ---
FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/chaincode/chaincode /app/chaincode

EXPOSE 9999
CMD ["/app/chaincode"]