# Native jobs export each web image by digest before joining the versioned index.
variable "NATIVE_BY_DIGEST" { default = "false" }

variable "VERSION" {
  default = "0.0.0"
}

group "default" {
  targets = ["api", "web"]
}

target "base" {
  platforms = ["linux/amd64", "linux/arm64"]
  attest = [
    "type=provenance,mode=max",
    "type=sbom"
  ]
}

target "api" {
  inherits = ["base"]
  context = "."
  dockerfile = "deploy/docker/python.Dockerfile"
  tags = [
    "ghcr.io/resana-ai/masir/api:${VERSION}"
  ]
}

target "web" {
  inherits = ["base"]
  context = "."
  dockerfile = "deploy/docker/next.Dockerfile"
  tags = NATIVE_BY_DIGEST == "true" ? [] : [
    "ghcr.io/resana-ai/masir/web:${VERSION}"
  ]
}
