class Fdc < Formula
  desc "Pool heterogeneous compute for inference"
  homepage "https://0markill.github.io/fdc-cli/"
  version "0.4.3"
  license any_of: ["Apache-2.0", "MIT"]

  # scripts/dist_sync.py stamps these URLs and hashes from finalized dist-release assets.
  on_macos do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.3/fdc-aarch64-apple-darwin.tar.gz"
      sha256 "8526f1a65762ca7a2ee8bee5278f11c0f0f05d2dc330445c164c44cae64821f4"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.3/fdc-x86_64-apple-darwin.tar.gz"
      sha256 "d16332338757155166bad0e2bf959154cd85e5bdf0213bb9b303804683b0b03e"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.3/fdc-aarch64-unknown-linux-gnu.tar.gz"
      sha256 "614812b7b6212f3cc9925d53daa49781e7303e76beb7a486ff1f7c49ddbb297a"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.3/fdc-x86_64-unknown-linux-gnu.tar.gz"
      sha256 "44309e21f016320f164918d4faa60e78eb7898a506dca86adc17ca7e774a02dc"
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
