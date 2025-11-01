# START OF FILE handlers/helpers.py
import logging
import re
from functools import wraps
from telegram import Update, Message, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from telegram.error import BadRequest

import database

logger = logging.getLogger(__name__)


# --- NEW: Function and Decorator for Force Join ---

async def is_user_in_channel(bot, user_id: int, channel_id: str) -> bool:
    """Checks if a user is a member of a channel."""
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.error(f"Error checking user {user_id} in channel {channel_id}: {e}. Ensure bot is admin in the channel.")
        # If the bot can't check, it's safer to deny access and alert the admin.
        return False

def check_bot_status(func):
    """
    Decorator to check if the bot is enabled (bot_status = 'ON') before executing user commands.
    Admins bypass this check.
    """
    @wraps(func)
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        
        if database.is_admin(user_id):
            return await func(update, context, *args, **kwargs)
        
        bot_status = database.get_setting('bot_status', 'ON')
        if bot_status != 'ON':
            text = (
                "🔧 *Bot Temporarily Disabled*\n\n"
                "The bot is currently undergoing maintenance or updates. "
                "Please check back later.\n\n"
                "Thank you for your patience!"
            )
            if update.callback_query:
                await update.callback_query.answer("Bot is temporarily disabled", show_alert=True)
                await update.callback_query.edit_message_text(
                    text,
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await update.message.reply_text(
                    text,
                    parse_mode=ParseMode.MARKDOWN
                )
            return
        
        return await func(update, context, *args, **kwargs)
    
    return wrapped

def require_channel_membership(func):
    """
    Decorator to check if a user is in the required channel before executing a command.
    """
    @wraps(func)
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        channel_id = context.bot_data.get('force_join_channel_id')
        if not channel_id or not str(channel_id).strip():
            # Feature is disabled, proceed as normal.
            return await func(update, context, *args, **kwargs)

        user_id = update.effective_user.id
        if database.is_admin(user_id):
            # Admins can always bypass the check.
            return await func(update, context, *args, **kwargs)

        is_member = await is_user_in_channel(context.bot, user_id, channel_id)

        if is_member:
            return await func(update, context, *args, **kwargs)
        else:
            # User is not a member, show the required message.
            text = (
                "👋 *Access Denied*\n\n"
                "To use this bot, you must first join our official channel. "
                "This helps us prevent spam and keep the community safe.\n\n"
                "Please join the channel and then click the button below."
            )
            
            # Create a valid URL for the channel
            url_channel_id = str(channel_id)
            if url_channel_id.startswith('@'):
                join_url = f"https://t.me/{url_channel_id.lstrip('@')}"
            else:
                logger.warning(f"Force Join is using a numeric ID ({channel_id}). This may not work correctly for private channels unless it's a public link. Using a public @username is recommended.")
                join_url = f"https://t.me/c/{url_channel_id.replace('-100', '')}/1" # Fallback guess

            keyboard = [
                [InlineKeyboardButton("➡️ Join Channel", url=join_url)],
                [InlineKeyboardButton("✅ I Have Joined", callback_data="check_join_status")]
            ]
            
            # Send or edit the message
            if update.callback_query:
                await update.callback_query.answer()
                await update.callback_query.edit_message_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await update.message.reply_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode=ParseMode.MARKDOWN
                )
            return

    return wrapped

# --- END NEW ---


def admin_required(func):
    """Decorator to ensure a user is an admin before executing a function."""
    @wraps(func)
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if not database.is_admin(user_id):
            if update.callback_query:
                await update.callback_query.answer("🚫 Access Denied", show_alert=True)
            return
        return await func(update, context, *args, **kwargs)
    return wrapped

def escape_markdown(text: str, version: int = 2) -> str:
    """Helper function to escape telegram markdown characters."""
    if not isinstance(text, str):
        text = str(text)
    if version == 1:
        escape_chars = r'_*`['
        return re.sub(f'([{re.escape(escape_chars)}])', r'\\\1', text)
    else: # version 2
        # --- FIX: Added the hyphen '-' to the list of characters to escape ---
        escape_chars = r'_*[]()~`>#+-=|{}.!'
        return re.sub(f'([{re.escape(escape_chars)}])', r'\\\1', text)

async def try_edit_message(query: 'CallbackQuery', text: str, reply_markup: InlineKeyboardMarkup):
    """A safe wrapper to edit messages, ignoring 'not modified' errors."""
    try:
        if query and query.message:
            await query.edit_message_text(
                text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN_V2,
                disable_web_page_preview=True
            )
    except BadRequest as e:
        if "Message is not modified" not in str(e):
            logger.error(f"BadRequest editing message for cb {query.data}: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"Error editing message for cb {query.data}: {e}", exc_info=True)

def create_pagination_keyboard(prefix, current_page, total_items, items_per_page=5):
    """Creates a simple 'Prev'/'Next' pagination keyboard."""
    buttons = []
    total_pages = (total_items + items_per_page - 1) // items_per_page if total_items > 0 else 1
    if total_pages <= 1:
        return []
    
    row = []
    if current_page > 1:
        row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"{prefix}_{current_page-1}"))
    if current_page < total_pages:
        row.append(InlineKeyboardButton("Next ➡️", callback_data=f"{prefix}_{current_page+1}"))
    if row:
        buttons.append(row)
    return buttons

def create_advanced_pagination(prefix, current_page, total_items, items_per_page=10):
    """Creates the advanced pagination bar: First, -5, Prev, Next, +5, Last."""
    buttons = []
    total_pages = (total_items + items_per_page - 1) // items_per_page if total_items > 0 else 1
    if total_pages <= 1:
        return []
    
    row = []
    # First and -5
    if current_page > 1:
        row.append(InlineKeyboardButton("⏪ First", callback_data=f"{prefix}_1"))
    if current_page > 5:
        row.append(InlineKeyboardButton("◀️ -5", callback_data=f"{prefix}_{current_page-5}"))
    
    # Prev and Next
    if current_page > 1:
        row.append(InlineKeyboardButton("⬅️ Back", callback_data=f"{prefix}_{current_page-1}"))
    
    # Page indicator
    if total_pages > 1:
        row.append(InlineKeyboardButton(f"Page {current_page}/{total_pages}", callback_data="noop"))
        
    if current_page < total_pages:
        row.append(InlineKeyboardButton("Next ➡️", callback_data=f"{prefix}_{current_page+1}"))

    # +5 and Last
    if current_page < total_pages - 4:
        row.append(InlineKeyboardButton("+5 ▶️", callback_data=f"{prefix}_{current_page+5}"))
    if current_page < total_pages:
        row.append(InlineKeyboardButton("Last ⏩", callback_data=f"{prefix}_{total_pages}"))

    if row:
        buttons.append(row)
    return buttons