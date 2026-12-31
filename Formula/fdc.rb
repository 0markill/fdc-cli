class Fdc < Formula
  desc "Pool heterogeneous compute for inference"
  homepage "https://0markill.github.io/fdc-cli/"
  version "0.4.0"
  license any_of: ["Apache-2.0", "MIT"]

  # scripts/dist_sync.py stamps these URLs and hashes from finalized dist-release assets.
  on_macos do
    on_arm do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.0/fdc-aarch64-apple-darwin.tar.gz"
      sha256 "bace2b942de907a543d2626a1cbf2cd2cce89dee63165699b9666e3c599d04b6"
    end
    on_intel do
      url "https://github.com/0markill/fdc-cli/releases/download/v0.4.0/fdc-x86_64-apple-darwin.tar.gz"
      sha256 "0000000000000000000000000000000000000000000000000000000000000000"
    end
  end

  on_linux do
    depends_on arch: :x86_64
    url "https://github.com/0markill/fdc-cli/releases/download/v0.4.0/fdc-x86_64-unknown-linux-gnu.tar.gz"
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
