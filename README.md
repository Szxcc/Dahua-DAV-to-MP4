<div align="center">

# Dahua DAV to MP4

### A Professional & Portable Dahua Video Converter for Windows

Convert Dahua CCTV recordings into standard MP4 videos with ease.

**Developed by NM.Alpha**

[![Latest Release](https://img.shields.io/github/v/release/Szxcc/Dahua-DAV-to-MP4?style=for-the-badge&color=blue)](https://github.com/Szxcc/Dahua-DAV-to-MP4/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-blue?style=for-the-badge&logo=windows)](https://github.com/Szxcc/Dahua-DAV-to-MP4)
[![Architecture](https://img.shields.io/badge/Architecture-x64-informational?style=for-the-badge)](https://github.com/Szxcc/Dahua-DAV-to-MP4)

[**Download Latest Version**](https://github.com/Szxcc/Dahua-DAV-to-MP4/releases/latest) · [Report an Issue](https://github.com/Szxcc/Dahua-DAV-to-MP4/issues)

</div>

---

## Overview

**Dahua DAV to MP4** is a lightweight, portable Windows application designed to convert Dahua DVR and CCTV video recordings (`.dav`) into widely compatible MP4 video files.

Built with a modern graphical interface, the application provides multiple conversion modes, optional video trimming, adjustable CPU thread usage, and real-time conversion progress monitoring.

The portable release includes the required application components and FFmpeg tools, allowing users to get started without installing Python or FFmpeg separately.

## Features

- **DAV to MP4 Conversion** — Convert Dahua `.dav` recordings into standard MP4 files.
- **Original Quality Mode** — Preserve the original video streams without re-encoding when supported.
- **H.264 Conversion** — Create MP4 videos with broad device and media-player compatibility.
- **Fast Conversion Mode** — Use a faster encoding preset when conversion speed is a priority.
- **Video Trimming** — Select a specific start and end time for conversion.
- **Adjustable CPU Threads** — Configure CPU thread usage for mobile conversion modes.
- **Video Information Detection** — Retrieve source video information before conversion.
- **Drag & Drop Support** — Add recordings by dragging files into the application.
- **Progress Monitoring** — Track conversion progress through the graphical interface.
- **Conversion Cancellation** — Cancel an ongoing conversion when needed.
- **Portable Package** — Run the packaged application without a separate Python or FFmpeg installation.

## Conversion Modes

Choose the conversion mode that best matches your requirements.

| Mode | Description | Recommended For |
|---|---|---|
| Original Quality | Stream copy without video re-encoding when supported. | Preserving the original video stream |
| Mobile Compatible - H.264 | H.264 encoding with balanced quality and compatibility. | Phones, tablets, and common media players |
| Fast Mobile - H.264 | H.264 encoding using a faster encoding preset. | Faster conversion |

**Note:** Original Quality mode does not re-encode the video stream. Compatibility depends on the source stream and the target MP4 container.

## User Guide

Follow the visual guides below to learn how to use the application.

### English Guide

<div align="center">

![Dahua DAV to MP4 - English User Guide](guide-en.png)

</div>

### راهنمای فارسی

<div align="center">

![Dahua DAV to MP4 - Persian User Guide](guide-fa.png)

</div>

## Quick Start

1. Download the latest Windows release.
2. Extract the downloaded ZIP archive.
3. Run `Dahua-DAV-to-MP4.exe`.
4. Select a DAV recording or drag and drop it into the application.
5. Choose your preferred conversion mode.
6. Configure optional trimming and CPU thread settings if required.
7. Select the output folder.
8. Click **CONVERT TO MP4** and wait for the conversion to finish.

Your converted MP4 file will be saved in the selected output location.

## System Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows 10 or Windows 11 |
| Architecture | 64-bit (x64) |
| Python | Not required for the portable release |
| FFmpeg | Included in the portable release |
| Internet Connection | Not required for normal conversion |

## Download

Get the latest portable Windows version from the official GitHub Releases page.

<div align="center">

### [Download Dahua DAV to MP4 — Latest Release](https://github.com/Szxcc/Dahua-DAV-to-MP4/releases/latest)

**Windows x64 · Portable ZIP · No separate installation required**

</div>

## Technical Information

| Component | Technology |
|---|---|
| Programming Language | Python |
| GUI Framework | PySide6 |
| Video Processing | FFmpeg / FFprobe |
| Application Packaging | PyInstaller |
| Video Output | MP4 / H.264 |

## Third-Party Software & Licenses

This application uses third-party components, including:

- **FFmpeg** — Video processing and conversion.
- **Qt for Python (PySide6)** — Graphical user interface.
- **PyInstaller** — Application packaging.

Third-party software remains subject to its respective license terms.

For additional information, see:

- `THIRD-PARTY-NOTICES.txt`
- `FFmpeg-build-info.txt`
- `GPL-3.0.txt`
- `LGPL-3.0.txt`
- `FFmpeg-source-74e4393595.zip`

## Bug Reports & Feedback

Found a problem or have a suggestion?

Please open an issue on GitHub:

[**Submit an Issue**](https://github.com/Szxcc/Dahua-DAV-to-MP4/issues)

When reporting a problem, include:
- A brief description of the issue.
- The conversion mode being used.
- Relevant error messages, if available.
- Steps to reproduce the problem.

## Developer

<div align="center">

**NM.Alpha**

Dahua DAV to MP4

[GitHub Repository](https://github.com/Szxcc/Dahua-DAV-to-MP4)

</div>

---

<div align="center">

**Dahua DAV to MP4 — Simple. Portable. Practical.**

</div>
