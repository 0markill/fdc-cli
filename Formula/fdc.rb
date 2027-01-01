class Fdc < Formula
  desc "Pool heterogeneous compute for inference"
  homepage "https://0markill.github.io/fdc-cli/"
  version "0.4.1"
  license any_of: ["Apache-2.0", "MIT"]

  # scripts/dist_sync.py stamps these URLs and hashes from finalized dist-release assets.
  on_macos do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.1/fdc-aarch64-apple-darwin.tar.gz"
      sha256 "a79bd61c5c2e3dcf23fcd58f3258b3fd41221cc58cfa6e9ade4f7ededaa907e6"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.1/fdc-x86_64-apple-darwin.tar.gz"
      sha256 "0000000000000000000000000000000000000000000000000000000000000000"
    end
  end

  on_linux do
    depends_on arch: :x86_64
    url "https://github.com/0markill/fdc-cli/releases/download/v0.4.1/fdc-x86_64-unknown-linux-gnu.tar.gz"
    sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  end

  def install
    bin.install "fdc"
    (bin/"plugins").install Dir["plugins/*"]
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/fdc --version")
  end
end
