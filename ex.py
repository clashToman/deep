import argostranslate.package
import argostranslate.translate

# List of global languages (English ↔ other major languages)
world_languages = [
    ("en", "fr"),  # English ↔ French
    ("en", "de"),  # English ↔ German
    ("en", "es"),  # English ↔ Spanish
    ("en", "it"),  # English ↔ Italian
    ("en", "ru"),  # English ↔ Russian
    ("en", "zh"),  # English ↔ Chinese (Simplified)
    ("en", "ja"),  # English ↔ Japanese
    ("en", "ko"),  # English ↔ Korean
    ("en", "ar"),  # English ↔ Arabic
    ("en", "pt"),  # English ↔ Portuguese
    ("en", "tr"),  # English ↔ Turkish
    ("en", "vi"),  # English ↔ Vietnamese
    ("en", "th"),  # English ↔ Thai
    ("en", "sw"),  # English ↔ Swahili
]

print("🔍 Updating Argos Translate package index...")
argostranslate.package.update_package_index()

available_packages = argostranslate.package.get_available_packages()

# Download and install selected packages
for from_code, to_code in world_languages:
    try:
        pkg = next(p for p in available_packages if p.from_code == from_code and p.to_code == to_code)
        print(f"🌍 Downloading: {pkg}")
        download_path = pkg.download()
        argostranslate.package.install_from_path(download_path)
        print(f"✅ Installed: {from_code} → {to_code}")
    except StopIteration:
        print(f"⚠️ Package not found: {from_code} → {to_code}")

print("🎉 All selected world language packages installed!")
