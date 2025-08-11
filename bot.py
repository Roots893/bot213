"""
Telegram Bot implementation for YouTube video/audio downloading
"""
import os
import logging
import asyncio
import hashlib
import time
import psutil
from datetime import datetime, timedelta
from collections import defaultdict, deque
from asyncio import Queue, Semaphore
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    CallbackQueryHandler, 
    ContextTypes, 
    MessageHandler, 
    filters
)
from downloader import YouTubeDownloader
from utils import validate_video_url, format_file_size, cleanup_file

logger = logging.getLogger(__name__)

class YouTubeBot:
    def __init__(self, token):
        self.token = token
        self.downloader = YouTubeDownloader()
        self.url_cache = {}  # Store URLs with short IDs for callback data
        
        # Performance monitoring
        self.active_downloads = 0
        self.max_concurrent_downloads = 5  # Adjustable based on system load
        self.download_semaphore = Semaphore(self.max_concurrent_downloads)
        self.download_queue = Queue()
        self.stats = {
            'total_requests': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'queue_size': 0
        }
        
    def run(self):
        """Start the bot"""
        app = ApplicationBuilder().token(self.token).build()
        
        # Add handlers
        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("stats", self.stats_command))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        app.add_handler(CallbackQueryHandler(self.handle_button_click))
        
        logger.info("Bot started successfully with performance monitoring")
        app.run_polling(allowed_updates=Update.ALL_TYPES)
    
    def check_system_load(self):
        """Check system resources and adjust concurrent downloads"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            
            # Adjust max concurrent downloads based on system load
            if cpu_percent > 80 or memory.percent > 85:
                self.max_concurrent_downloads = max(2, self.max_concurrent_downloads - 1)
                logger.warning(f"High system load detected. Reducing concurrent downloads to {self.max_concurrent_downloads}")
            elif cpu_percent < 50 and memory.percent < 70:
                self.max_concurrent_downloads = min(8, self.max_concurrent_downloads + 1)
                
            return cpu_percent < 90 and memory.percent < 90
        except Exception as e:
            logger.error(f"Error checking system load: {e}")
            return True
    
    def generate_url_id(self, url):
        """Generate a short ID for URL to use in callback data"""
        # Create a short hash of the URL
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        self.url_cache[url_hash] = url
        return url_hash
    
    def get_url_from_id(self, url_id):
        """Retrieve URL from short ID"""
        return self.url_cache.get(url_id)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        if not update.message:
            return
            
        # Create keyboard with 3 buttons
        keyboard = [
            [KeyboardButton("📥 Скачать видео по ссылке")],
            [KeyboardButton("ℹ️ Помощь")],
            [KeyboardButton("👨‍💻 Автор")]
        ]
        
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)
        
        welcome_message = (
            "🎬 Добро пожаловать в Video Downloader Bot!\n\n"
            "Выберите действие:"
        )
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command - redirect to keyboard help"""
        if not update.message:
            return
            
        await update.message.reply_text(
            "📖 Здесь ты можешь скачать фото/видео из 5 сервисов:\n\n"
            "• YouTube/Shorts\n"
            "• TikTok\n"
            "• Instagram\n"
            "• Pinterest"
        )
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command - show bot performance statistics"""
        if not update.message:
            return
            
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            
            stats_message = (
                f"📊 Bot Performance Statistics\n\n"
                f"🔄 Total Requests: {self.stats['total_requests']}\n"
                f"✅ Successful Downloads: {self.stats['successful_downloads']}\n"
                f"❌ Failed Downloads: {self.stats['failed_downloads']}\n"
                f"⏳ Active Downloads: {self.active_downloads}\n"
                f"🎯 Max Concurrent: {self.max_concurrent_downloads}\n\n"
                f"💻 System Resources:\n"
                f"🖥️ CPU Usage: {cpu_percent:.1f}%\n"
                f"💾 Memory Usage: {memory.percent:.1f}%\n"
                f"📦 Available Memory: {memory.available / (1024**3):.1f} GB\n\n"
                f"🚀 System Status: {'🟢 Optimal' if cpu_percent < 70 and memory.percent < 80 else '🟡 High Load' if cpu_percent < 90 else '🔴 Overloaded'}"
            )
            
            await update.message.reply_text(stats_message)
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            await update.message.reply_text("❌ Unable to retrieve statistics at this time.")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages (button clicks and URLs)"""
        if not update.effective_user or not update.message or not update.message.text:
            return
            
        user_id = update.effective_user.id
        message_text = update.message.text.strip()
        
        # Handle button clicks
        if message_text == "📥 Скачать видео по ссылке":
            await update.message.reply_text("📎 Отправляй мне ссылку на фото/видео")
            return
        elif message_text == "ℹ️ Помощь":
            await update.message.reply_text(
                "📖 Здесь ты можешь скачать фото/видео из 5 сервисов:\n\n"
                "• YouTube/Shorts\n"
                "• TikTok\n"
                "• Instagram\n"
                "• Pinterest"
            )
            return
        elif message_text == "👨‍💻 Автор":
            await update.message.reply_text(
                "👨‍💻 [Автор](https://t.me/DNRUV)\n"
                "📢 [Канал](https://t.me/RootsPython)",
                parse_mode='Markdown'
            )
            return
        
        # Check system load and adjust if needed
        if not self.check_system_load():
            await update.message.reply_text(
                "🔧 System is currently under high load. Please try again in a few moments."
            )
            return
            
        # Update statistics
        self.stats['total_requests'] += 1
        
        # Validate video URL
        if not validate_video_url(message_text):
            await update.message.reply_text(
                "❌ Invalid video URL. Please send a valid video link.\n\n"
                "✅ Supported platforms:\n"
                "• YouTube: https://www.youtube.com/watch?v=VIDEO_ID\n"
                "• YouTube Shorts: https://www.youtube.com/shorts/VIDEO_ID\n"
                "• TikTok: https://www.tiktok.com/@user/video/123456\n"
                "• Instagram: https://www.instagram.com/p/POST_ID/\n"
                "• Instagram Reels: https://www.instagram.com/reel/REEL_ID/\n"
                "• Pinterest: https://www.pinterest.com/pin/123456789/"
            )
            return
        
        # Show loading message
        loading_message = await update.message.reply_text("🔍 Analyzing video...")
        
        try:
            # Get video info
            video_info = await self.downloader.get_video_info(message_text)
            
            if not video_info:
                await loading_message.edit_text(
                    "❌ Could not retrieve video information. "
                    "Please check the URL and try again."
                )
                return
            
            # Generate short URL ID for callback data
            url_id = self.generate_url_id(message_text)
            
            # Create download options keyboard
            keyboard = [
                [InlineKeyboardButton("🎵 Audio (MP3)", callback_data=f"audio|{url_id}")],
                [InlineKeyboardButton("📹 Video 360p", callback_data=f"360p|{url_id}"), 
                 InlineKeyboardButton("📹 Video 720p", callback_data=f"720p|{url_id}")],
                [InlineKeyboardButton("📹 Video 1080p HD", callback_data=f"1080p|{url_id}"), 
                 InlineKeyboardButton("📹 Video 1440p QHD", callback_data=f"1440p|{url_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            # Format video info message
            info_message = (
                f"🎬 **{video_info['title']}**\n"
                f"⏱️ Duration: {video_info['duration']}\n"
                f"👁️ Views: {video_info.get('view_count', 'N/A')}\n"
                f"📺 Channel: {video_info.get('uploader', 'N/A')}\n\n"
                f"Choose your preferred download format:"
            )
            
            await loading_message.edit_text(
                info_message, 
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error processing video URL {message_text}: {e}")
            await loading_message.edit_text(
                "❌ An error occurred while processing the video. "
                "Please try again or contact support if the problem persists."
            )
    
    async def handle_button_click(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard button clicks"""
        if not update.callback_query or not update.effective_user:
            return
            
        query = update.callback_query
        user_id = update.effective_user.id
        
        await query.answer()
        
        try:
            # Parse callback data
            if not query.data:
                return
            format_type, url_id = query.data.split("|", 1)
            
            # Retrieve original URL from cache
            url = self.get_url_from_id(url_id)
            if not url:
                await query.edit_message_text("❌ Session expired. Please send the video URL again.")
                return
            
            # Check system load before processing
            if not self.check_system_load():
                await query.edit_message_text(
                    "🔧 System is currently under high load. Please try again in a few moments."
                )
                return
            
            # Use semaphore to limit concurrent downloads
            async with self.download_semaphore:
                self.active_downloads += 1
                try:
                    # Show processing message with queue position
                    processing_message = f"📥 Downloading {format_type}... (Active downloads: {self.active_downloads}/{self.max_concurrent_downloads})"
                    await query.edit_message_text(processing_message)
                    
                    # Download the file
                    file_path = await self.downloader.download(url, format_type)
                    
                    if file_path:
                        self.stats['successful_downloads'] += 1
                    else:
                        self.stats['failed_downloads'] += 1
                        
                finally:
                    self.active_downloads -= 1
            
            if not file_path or not os.path.exists(file_path):
                await query.edit_message_text(
                    f"❌ Failed to download {format_type}. "
                    "The requested quality might not be available."
                )
                return
            
            # Check file size (Telegram limit is 50MB for bots)
            file_size = os.path.getsize(file_path)
            max_size = 50 * 1024 * 1024  # 50MB in bytes
            
            if file_size > max_size:
                cleanup_file(file_path)
                await query.edit_message_text(
                    f"❌ File too large ({format_file_size(file_size)}). "
                    "Telegram bot limit is 50MB. Try a lower quality format."
                )
                return
            
            # Send the file
            await query.edit_message_text("📤 Uploading file...")
            
            try:
                if not query.message:
                    return
                    
                with open(file_path, 'rb') as file:
                    chat_id = query.message.chat.id if query.message.chat else None
                    if not chat_id:
                        return
                        
                    if format_type == "audio":
                        await context.bot.send_audio(
                            chat_id=chat_id,
                            audio=file,
                            caption="🎵 Your audio file is ready!"
                        )
                    else:
                        await context.bot.send_video(
                            chat_id=chat_id,
                            video=file,
                            caption=f"📹 Your video ({format_type}) is ready!"
                        )
                
                await query.edit_message_text("✅ Download completed successfully!")
                
            except Exception as send_error:
                logger.error(f"Error sending file: {send_error}")
                await query.edit_message_text(
                    "❌ Failed to send the file. It might be too large or corrupted."
                )
            
            finally:
                # Clean up the downloaded file
                cleanup_file(file_path)
        
        except Exception as e:
            logger.error(f"Error in button click handler: {e}")
            await query.edit_message_text(
                "❌ An unexpected error occurred. Please try again."
            )
