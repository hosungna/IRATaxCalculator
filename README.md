# IRA Tax Benefit Calculator (Android)

A free, offline **Traditional IRA tax-savings calculator** for the **2025 and 2026** tax years. Enter your AGI, contribution and filing status: the app works out how much is actually **deductible** (including the workplace-plan phase-out), prices it against the **federal brackets** and your **state marginal rate**, and shows the true out-of-pocket cost.

**Package:** `com.hosungna.irataxcalc` · **Version:** 1.0.0 (versionCode 1) · **minSdk 24 / targetSdk 36 / compileSdk 36**

Build stack: Android Gradle Plugin 8.7.3, Kotlin 2.0.21, AndroidX Core KTX 1.15.0, play-services-ads 23.6.0, Gradle 8.10.2 (GitHub Actions). No Compose — the UI is the original Muse calculator HTML/CSS/JS bundled in `app/src/main/assets/index.html`, hosted in a full-screen WebView shell with genuine native features.

## What the app does

- **Tax year** 2025 / 2026 with exact limits: $7,000 / $8,000 (50+) for 2025 and $7,500 / $8,600 (50+) for 2026.
- **AGI** (slider + numeric field) and **Traditional IRA contribution** (slider + numeric field, up to the annual limit + catch-up).
- **Filing status:** Single, Married filing jointly, Head of household, Married filing separately.
- **Workplace-plan coverage:** covered by a plan at work / only spouse covered / neither — applies the IRS phase-out ranges (2026: $81,000–$91,000 single & HoH, $129,000–$149,000 MFJ, $0–$10,000 MFS, $242,000–$252,000 spouse-covered MFJ; 2025: $79,000–$89,000 / $126,000–$146,000 / $0–$10,000 / $236,000–$246,000) with the IRS worksheet rounding (next $10, $200 floor).
- **All 50 states + DC** with editable marginal rate; notes no-income-tax states (AK, FL, NV, NH, SD, TN, TX, WA, WY) and the states with no IRA deduction (MA, NJ, PA → state savings $0).
- **Age 50+ catch-up**, **4 scenario presets**, **Max out** button, **excess contribution** and **fully phased-out** alerts, **Before/After table** (AGI, taxable income, federal tax, state tax, total saved), **federal bracket bar** with before/after markers, **Copy summary** and **Share summary**.
- Light and dark themes follow the system (`prefers-color-scheme`); all inputs are saved to `localStorage` and restored on the next launch.

## Native shell (MainActivity.kt)

- **Edge-to-edge** with our own insets handling (`WindowInsetsCompat`: system bars + display cutout + IME): branded chrome behind the status bar and navigation bar (`#0B6B4A` light / `#122E3D` dark from `values/` + `values-night/`), page background `#EEF1EE` / `#0D1512`.
- **AdMob banner** pinned at the bottom in a dedicated container (never overlaps content), revealed only after `onAdLoaded`, hidden on load failure. App ID in `AndroidManifest.xml`, banner unit in `MainActivity.kt`.
- **JS bridge `AndroidBridge`** exposed to the page:
  - `share(text)` → native `ACTION_SEND` share sheet
  - `copy(text)` → `ClipboardManager` + "Summary copied" toast + haptic tick
  - `haptic()` → `HapticFeedbackConstants.KEYBOARD_TAP`
- External links (irs.gov sources) open in the browser; back button walks WebView history.
- The bundled HTML makes **zero network requests** (Google Fonts links removed; system sans / mono fallbacks; small-screen CSS fixes so nothing overflows at 360 dp).

## Tax math sanity check

`tools/sanity_test.py` is an independent Python re-implementation of the IRS rules (brackets, standard deductions, limits, phase-out worksheet, state flags) checked against 18 scenarios — including Single $75k CA 2026 ($2,347.50 saved), MFJ $180k TX 2026 (fully phased out → $0), phase-out cases, age 50+ catch-up, bracket crossing, and MA/NJ/PA ($0 state deduction). All 18 pass; the same 18 scenarios were also driven through the real HTML in headless Chromium with identical results.

Known simplifications (also disclosed in the app): standard deduction only (no itemized deductions, capital-gain rates, credits, AMT, 65+ extra standard deduction), state savings = deductible × entered marginal rate, prefilled state rates are typical marginal rates (editable).

## AdMob (real units — do not overwrite with test IDs)

- App ID in `AndroidManifest.xml`: `ca-app-pub-2947983745736162~7791610394`
- Banner unit in `MainActivity.kt`: `ca-app-pub-2947983745736162/6478528720` ("Bottom Banner")

## Project layout

```
irataxcalc-repo/
  settings.gradle.kts, build.gradle.kts, gradle.properties
  gradlew, gradlew.bat, gradle/wrapper/*          → Gradle 8.10.2 wrapper
  .github/workflows/build.yml                     → debug APK + unsigned release AAB artifacts
  keystore.properties.example
  LICENSE
  privacy_policy.html
  play_store_listing.md
  tools/sanity_test.py                            → independent math check (18 scenarios)
  tools/make_icons.py                             → Pillow generator for icon, feature graphic, mipmaps
  app/build.gradle.kts                            → versionCode 1, versionName "1.0.0", bundle language enableSplit = false
  app/src/main/AndroidManifest.xml                → real AdMob App ID
  app/src/main/assets/index.html                  → the offline calculator (single file)
  app/src/main/java/com/hosungna/irataxcalc/MainActivity.kt
  app/src/main/res/values|values-night/…          → colors, styles (light/dark), strings
  app/src/main/res/mipmap-*                       → launcher icons (adaptive + legacy)
```

## Cloud build (GitHub Actions)

1. Push the contents of `irataxcalc-repo/` to the `hosungna/IRATaxCalculator` repo `main` branch.
2. The `Build Android App` workflow runs `gradle assembleDebug` and `gradle bundleRelease` (Gradle 8.10.2, JDK 17) and uploads `IRATaxCalculator-debug-apk` and `IRATaxCalculator-release-aab`.

## Release signing

The upload keystore is `downloads/irataxcalc-upload.p12` (PKCS#12, alias `irataxcalc`, RSA 2048, valid ~27 years); its password and a base64 backup are kept in the vault as `IRATAXCALC_KEYSTORE_PASSWORD` / `IRATAXCALC_KEYSTORE_BASE64`. For a local signed build, copy `keystore.properties.example` to `keystore.properties` (git-ignored) and fill in the keystore path/passwords. Upload artifacts are JAR-signed (`META-INF/MANIFEST.MF`, `.SF`, `.RSA` with SHA-256, via `openssl cms`) before uploading to Play Console.
