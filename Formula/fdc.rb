class Fdc < Formula
  desc "Pool heterogeneous compute for inference"
  homepage "https://0markill.github.io/fdc-cli/"
  version "0.4.2"
  license any_of: ["Apache-2.0", "MIT"]

  # scripts/dist_sync.py stamps these URLs and hashes from finalized dist-release assets.
  on_macos do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.2/fdc-aarch64-apple-darwin.tar.gz"
      sha256 "784e0902800b249886bba8527b63b213460e777205436122d333f2d28e2d890b"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.2/fdc-x86_64-apple-darwin.tar.gz"
      sha256 "febef9f15273053fe5fa70b4b0e5fbcf1438e95752473236c3985e2dd61d11b2"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.2/fdc-aarch64-unknown-linux-gnu.tar.gz"
      sha256 "028000729f29bbdcc5c7ca72a1d11ddfd9843d2be5c237f49b5e8208de402ca8"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.2/fdc-x86_64-unknown-linux-gnu.tar.gz"
      sha256 "d7d04af21d4d7e659506671057558fa08bae645d95e0d24eeb6df03c56406210"
    end
  end

  def install
    bin.install "fdc"
    (bin/"plugins").install Dir["plugins/*"]
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/fdc --version")
  end
end
