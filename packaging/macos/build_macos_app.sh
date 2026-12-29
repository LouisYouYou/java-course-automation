#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# JAVA共學趣自動化中心 — macOS 原生 .app 一鍵建置與簽署腳本
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
APP_NAME="JAVA共學趣自動化中心.app"
APP_DIR="$PROJECT_DIR/$APP_NAME"
CONTENTS_DIR="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS_DIR/MacOS"
RESOURCES_DIR="$CONTENTS_DIR/Resources"
BINARY_NAME="JavaCourseAutomation"
BUNDLE_ID="com.louisyouyou.java-course-automation"
APP_VERSION="1.1.0"

echo "================================================================"
echo "  建置 macOS 原生點擊啟動應用程式：$APP_NAME"
echo "  專案路徑：$PROJECT_DIR"
echo "================================================================"

for tool in swiftc sips plutil codesign python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "[ERROR] 缺少必要 macOS 建置工具：$tool" >&2
    exit 1
  fi
done

echo "[1/5] 準備應用程式目錄結構..."
rm -rf "$APP_DIR"
mkdir -p "$MACOS_DIR" "$RESOURCES_DIR"

echo "[2/5] 編譯原生 Swift AppKit 啟動器..."
SWIFT_CACHE_DIR="${TMPDIR:-/tmp}/jca-swift-module-cache"
mkdir -p "$SWIFT_CACHE_DIR"
CLANG_MODULE_CACHE_PATH="$SWIFT_CACHE_DIR" swiftc -O \
  -module-cache-path "$SWIFT_CACHE_DIR" \
  -framework AppKit \
  -framework Foundation \
  "$SCRIPT_DIR/Launcher.swift" \
  -o "$MACOS_DIR/$BINARY_NAME"
chmod +x "$MACOS_DIR/$BINARY_NAME"

echo "[3/5] 產生高解析度 AppIcon.icns 圖示..."
python3 "$SCRIPT_DIR/generate_icns.py" "$PROJECT_DIR" "$RESOURCES_DIR/AppIcon.icns"

echo "[4/5] 寫入 Info.plist 並檢查格式..."
cat > "$CONTENTS_DIR/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>zh_TW</string>
  <key>CFBundleDisplayName</key>
  <string>JAVA共學趣自動化中心</string>
  <key>CFBundleExecutable</key>
  <string>${BINARY_NAME}</string>
  <key>CFBundleIconFile</key>
  <string>AppIcon</string>
  <key>CFBundleIdentifier</key>
  <string>${BUNDLE_ID}</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>JAVA共學趣自動化中心</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>${APP_VERSION}</string>
  <key>CFBundleVersion</key>
  <string>${APP_VERSION}</string>
  <key>LSMinimumSystemVersion</key>
  <string>12.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>NSAppTransportSecurity</key>
  <dict>
    <key>NSAllowsLocalNetworking</key>
    <true/>
  </dict>
  <key>JCAProjectPath</key>
  <string>${PROJECT_DIR}</string>
</dict>
</plist>
EOF

plutil -lint "$CONTENTS_DIR/Info.plist"

echo "[5/5] 清除擴充屬性並進行本機 ad-hoc 程式碼簽署..."
xattr -cr "$APP_DIR" 2>/dev/null || true
codesign --force --deep --sign - "$APP_DIR"
codesign --verify --deep --strict "$APP_DIR"

echo ""
echo "✅ 建置完成：$APP_DIR"
echo "   可直接於 Finder 雙擊開啟，或拖曳至 Dock / 應用程式（/Applications）使用。"
