# Overview

This is a Telegram bot that allows users to download videos and audio from multiple platforms including YouTube, YouTube Shorts, TikTok, Instagram, and Pinterest. The bot provides an interactive interface where users can send video URLs and choose between different download formats (audio/MP3 or video in various qualities). It uses yt-dlp for downloading content and implements performance monitoring to optimize system resources.

# User Preferences

Preferred communication style: Simple, everyday language.
UI Language: Russian language interface with button navigation system.

# System Architecture

## Bot Framework
- **Telegram Bot API**: Uses python-telegram-bot library for handling user interactions
- **Async Architecture**: Built with asyncio for non-blocking operations and better performance
- **Handler-based Design**: Separates command handlers, message handlers, and callback query handlers

## Download Engine
- **yt-dlp Integration**: Leverages yt-dlp (YouTube-dl fork) for robust video/audio extraction
- **Temporary File Management**: Uses temporary directories for downloads with automatic cleanup
- **Thread Pool Execution**: Runs blocking download operations in separate threads to maintain responsiveness

## User Interface
- **Russian Language Interface**: Full Russian localization for better user experience
- **Main Menu Keyboard**: Three main buttons for easy navigation (Download, Help, Author)
- **Inline Keyboards**: Provides interactive buttons for format selection (audio/video quality options: 360p, 720p, 1080p HD, 1440p QHD)
- **Multi-Platform URL Validation**: Supports YouTube (including Shorts), TikTok, Instagram (Posts, Reels, IGTV), Pinterest, and other video platforms
- **Progress Feedback**: Shows video information before download and provides user feedback
- **URL Caching System**: Handles long TikTok URLs with short ID system for Telegram callback compatibility

## Performance & Scalability
- **No Rate Limiting**: Unlimited downloads per user for maximum usability
- **Concurrent Download Management**: Semaphore-based system limits simultaneous downloads (5-8 concurrent)
- **Adaptive Performance**: Automatically adjusts concurrent downloads based on CPU and memory usage
- **System Resource Monitoring**: Real-time tracking of CPU, memory, and system performance
- **Download Statistics**: Comprehensive tracking of successful/failed downloads and system metrics
- **Input Validation**: Validates video URLs and sanitizes filenames for safe file operations
- **Error Handling**: Comprehensive error handling with user-friendly error messages

## File Management
- **Temporary Storage**: Downloads files to temporary directories for processing
- **Automatic Cleanup**: Implements cleanup utilities to remove temporary files after use
- **File Size Formatting**: Provides human-readable file size display

# External Dependencies

## Core Libraries
- **python-telegram-bot**: Telegram Bot API wrapper for Python
- **yt-dlp**: YouTube video/audio downloader and information extractor
- **asyncio**: Python's built-in asynchronous I/O framework

## System Requirements
- **Environment Variables**: Requires BOT_TOKEN environment variable for Telegram Bot API authentication
- **File System**: Uses temporary file storage for download processing
- **Network Access**: Requires internet connectivity for YouTube content access and Telegram API communication

## Telegram Bot API
- **Bot Token Authentication**: Authenticates with Telegram using bot token
- **Webhook/Polling**: Uses polling method for receiving updates from Telegram
- **File Upload**: Utilizes Telegram's file upload capabilities for sending downloaded content

## YouTube Integration
- **yt-dlp Service**: Extracts video metadata and download streams from YouTube
- **Multiple Format Support**: Supports various video qualities and audio-only downloads
- **URL Pattern Recognition**: Handles different YouTube URL formats (youtube.com, youtu.be, embed, etc.)