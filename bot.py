import discord
from discord.ext import commands
import os, datetime, re, asyncio, random, json, math
from collections import defaultdict
from flask import Flask
from threading import Thread
import yt_dlp

# ═══════════════════════════════════════════════
#  INTENTS & BOT SETUP
# ═══════════════════════════════════════════════
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ═══════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════
OWNER_USERNAME    = "maxx_0607"
LOG_CHANNEL_NAME  = "mod-logs"
WELCOME_CHANNEL   = "welcome"
GOODBYE_CHANNEL   = "goodbye"
AUTOROLE_NAME     = None

BAD_TIMEOUT_MINUTES   = 1   # 1 minute timeout for bad words
WARN_KICK_THRESHOLD   = 3   # warns ke baad auto-kick
WARN_BAN_THRESHOLD    = 5   # warns ke baad auto-ban

# ─── PHISHING / SCAM DOMAINS ───
PHISHING_DOMAINS = [
    "grabify","iplogger","screenshotter","blasze","ps3cfw",
    "api.grabify","yoink","leakinfo","nitro-gift","free-nitro",
    "discordnitro","discord-gift","steamgift","steam-gift",
    "gift-steam","csgo-skin","free-csgo","claimnitro","claimdiscord",
    "discordapp.gift","discord.gift.","nitrogift","nitro.gift",
    "dlscord","dlscordapp","discordairdrop","discord-airdrop",
    "discorc","discorcl","discorcapp","ssteam","steamcommunity.ru",
    "steamcommunitv","steampowered.ru","free-robux","robuxgenerator",
    "robloxgenerator","freevbucks","vbucksgenerator","fortnite-free",
    "freeskins","skindex","minecraftfree","epicgames.gift",
    "twitch.gift","giftcardcodes","gift-card-generator",
    "paypal.gift","paypa1","paypai","amazon.gift","amaz0n",
    "linkvertise","bc.vc","shrink.pe","exe.io","za.gl",
    "fc.lc","gplinks","clk.sh","short.pe","ouo.io",
    "clicksfly","shrinkearn","payskip","skip.ads",
    "hackforums","nulled.to","cracked.io","exploit.in",
]

# ─── SUPER GALI LIST (Hindi + English + Variations) ───
RAW_BAD_WORDS = [
    # Hindi galiyan
    "mc","bc","bsdk","gandu","chutiya","lavda","maderchod","behenchod",
    "loda","gaand","randi","madarchod","bhenchod","bhosdi","harami",
    "haramzada","kamine","bakwaas","chut","bhosdike","lund","rand",
    "madar","behen","teri maa","teri bhen","teri ma","teri bhan",
    "tere baap","chodu","chod","chudai","chuday","bhosda","bhosdiwale",
    "gand","gandu","gandiya","lauda","laudu","lawda","lawdu",
    "maa ki aankh","maa ka","bhen ke","maa ke","bhen ka",
    "raand","raaand","randi","randwa","raandi","chakka",
    "hijra","hijda","kutiya","kutti","saala","saali","kamina",
    "kamini","dalla","dallay","bhad mein ja","bhad me ja",
    "jhaat","jhaatu","jhatu","tatti","tattu","gadha","gadhe",
    "ullu","ullupan","bevda","bevakoof","bewakoof","chutad",
    "bhosdi","ghanta","ghante","laude","lauda","laudey",
    "maa chod","baap chod","behen chod","bap ka","maa ka",
    "teri gaand","teri chut","tera lund","teri randi","sale",
    "sali","gaddha","gadha","pagal","pagle","ullu ka pattha",

    # English galiyan
    "fuck","shit","bitch","asshole","motherfucker","bastard",
    "dick","pussy","cunt","slut","whore","nigger","nigga",
    "faggot","retard","idiot","dumbass","jackass","dipshit",
    "bullshit","horseshit","goddamn","damn","hell","ass",
    "fucker","fuckoff","fuckup","fuckwit","fcuk","fck",
    "sh1t","b1tch","a55","d1ck","p0rn","pr0n","s3x",
    "cock","coock","c0ck","boob","boobs","tits","penis",
    "vagina","anal","anus","piss","pissoff","wanker","tosser",
    "twat","bellend","prick","knob","nob","wank","jerk",
    "douchebag","douche","scumbag","scum","trash","garbage",
    "loser","stupid","dumb","moron","imbecile","cretin",

    # Mixed / Hinglish
    "madarchod","behenchod","bhenchod","randichod","gaandmara",
    "chutmarke","lundbaaz","chutbaaz","gandbaaz","chutpanti",
    "bhosadike","maa chudao","baap ka","randike","chodd","choodu",
]

# Build a set of clean tokens for fast lookup
BAD_WORD_SET = set(RAW_BAD_WORDS)

# Leet-speak / evasion normalizer
def normalize(text: str) -> str:
    text = text.lower()
    replacements = {
        '@': 'a', '4': 'a', '3': 'e', '1': 'i', '!': 'i',
        '0': 'o', '$': 's', '5': 's', '7': 't', '+': 't',
        '8': 'b', '9': 'g', '(': 'c', ')': 'o', '#': 'h',
        '*': '', '_': '', '-': '', '.': '', ',': '', ' ': '',
    }
    for char, rep in replacements.items():
        text = text.replace(char, rep)
    # Remove all non-alphanumeric
    return re.sub(r'[^a-z0-9]', '', text)

def has_bad_word(text: str) -> bool:
    raw   = text.lower()
    clean = normalize(text)
    # Also check with just spaces removed (no leet normalizing)
    nospace = re.sub(r'\s+', '', raw)
    for word in BAD_WORD_SET:
        wclean = normalize(word)
        if (wclean in clean or
            word in raw or
            word.replace(' ', '') in nospace or
            word in nospace):
            return True
    # Regex: catch spaced-out words like "c h u t i y a"
    for word in BAD_WORD_SET:
        spaced = r'\W*'.join(re.escape(c) for c in word)
        if re.search(spaced, raw):
            return True
    return False

# ═══════════════════════════════════════════════
#  MEE6-STYLE XP / LEVELING SYSTEM
# ═══════════════════════════════════════════════
xp_data   = defaultdict(lambda: {"xp": 0, "level": 0, "messages": 0})
xp_cooldown = {}   # user_id → last xp timestamp

XP_PER_MSG   = (15, 25)   # random XP range per message
XP_COOLDOWN  = 60          # seconds between XP gains

def xp_for_level(level: int) -> int:
    return 5 * (level ** 2) + 50 * level + 100

def total_xp_for_level(level: int) -> int:
    return sum(xp_for_level(i) for i in range(level))

async def add_xp(message):
    uid = message.author.id
    now = datetime.datetime.utcnow().timestamp()
    if uid in xp_cooldown and now - xp_cooldown[uid] < XP_COOLDOWN:
        return
    xp_cooldown[uid] = now
    gained = random.randint(*XP_PER_MSG)
    xp_data[uid]["xp"]       += gained
    xp_data[uid]["messages"] += 1
    needed = xp_for_level(xp_data[uid]["level"])
    if xp_data[uid]["xp"] >= needed:
        xp_data[uid]["xp"]    -= needed
        xp_data[uid]["level"] += 1
        lvl = xp_data[uid]["level"]
        embed = discord.Embed(
            title="🎉 LEVEL UP!",
            description=f"{message.author.mention} is now **Level {lvl}**! 🚀",
            color=discord.Color.gold()
        )
        await message.channel.send(embed=embed)

# ═══════════════════════════════════════════════
#  MUSIC SYSTEM
# ═══════════════════════════════════════════════
music_queues  = defaultdict(list)   # guild_id → [url, ...]
now_playing   = {}                   # guild_id → title

YTDL_OPTS = {
    'format': 'bestaudio/best',
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0',
    'noplaylist': True,
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'opus',
    }],
}

FFMPEG_OPTS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn',
}

async def get_audio_url(query: str):
    loop = asyncio.get_event_loop()
    def extract():
        with yt_dlp.YoutubeDL({'format':'bestaudio','quiet':True,'default_search':'ytsearch','noplaylist':True}) as ydl:
            info = ydl.extract_info(query, download=False)
            if 'entries' in info:
                info = info['entries'][0]
            return info.get('url'), info.get('title', 'Unknown')
    return await loop.run_in_executor(None, extract)

async def play_next(ctx):
    gid = ctx.guild.id
    vc  = ctx.voice_client
    if not vc or not music_queues[gid]:
        now_playing.pop(gid, None)
        return
    url, title = music_queues[gid].pop(0)
    now_playing[gid] = title

    def after(error):
        if error:
            print(f"Music error: {error}")
        asyncio.run_coroutine_threadsafe(play_next(ctx), bot.loop)

    src = discord.FFmpegPCMAudio(url, **FFMPEG_OPTS)
    vc.play(discord.PCMVolumeTransformer(src, volume=0.8), after=after)
    embed = discord.Embed(title="🎵 Now Playing", description=f"**{title}**",
                          color=discord.Color.green())
    await ctx.send(embed=embed)

# ═══════════════════════════════════════════════
#  KEEP ALIVE
# ═══════════════════════════════════════════════
app = Flask('')

@app.route('/')
def home():
    return "🔥 GOLU 999 ONLINE"

def run():
    app.run(host='0.0.0.0', port=9000)

def keep_alive():
    Thread(target=run).start()

# ═══════════════════════════════════════════════
#  ANTI-SPAM STATE
# ═══════════════════════════════════════════════
spam_tracker     = defaultdict(list)
warn_db          = defaultdict(list)
raid_tracker     = []
nuke_tracker     = defaultdict(list)
last_messages    = defaultdict(str)
muted_roles      = {}
ghost_ping_cache = {}

SPAM_MSG_LIMIT    = 5
SPAM_TIME_WINDOW  = 5
CAPS_THRESHOLD    = 70
CAPS_MIN_LENGTH   = 8
MENTION_LIMIT     = 4
EMOJI_LIMIT       = 8
NEW_ACCOUNT_DAYS  = 7
RAID_JOIN_LIMIT   = 5
RAID_TIME_WINDOW  = 10
REPEAT_CHAR_LIMIT = 20
NUKE_ACTION_LIMIT = 3
NUKE_TIME_WINDOW  = 10
ATTACH_LIMIT      = 4    # max attachments/stickers in SPAM_TIME_WINDOW

# ─── EXTENDED SECURITY STATE ───
ignored_channels_db : dict[int, set] = {}   # guild_id → set of channel_ids
role_whitelist_db   : dict[int, set] = {}   # role_id  → set of features
auto_role_db        : dict[int, int] = {}   # guild_id → role_id
join_dm_db          : dict[int, str] = {}   # guild_id → DM message
guild_invites       : dict[int, dict]= {}   # guild_id → {code: invite}
invite_uses         : dict[str, int] = {}   # invite_code → uses count
attach_tracker      = defaultdict(list)     # user_id  → [timestamp, ...]
sticker_tracker     = defaultdict(list)     # user_id  → [timestamp, ...]

# ═══════════════════════════════════════════════
#  WHITELIST SYSTEM
# ═══════════════════════════════════════════════
# user_id → set of whitelisted features
# features: "gali", "links", "spam", "mentions", "emoji", "caps", "duplicate", "all"
whitelist_db: dict[int, set] = {}

WHITELIST_OPTIONS = [
    ("🤬 Gali Filter",        "gali",      "Gali bolne ki permission"),
    ("🔗 Links / Invites",    "links",     "Link aur Discord invite bhejne ki permission"),
    ("💬 Anti-Spam",          "spam",      "Jaldi jaldi message bhejne ki permission"),
    ("📢 Mass Mentions",      "mentions",  "Bahut saare log/role ping karne ki permission"),
    ("😂 Emoji Spam",         "emoji",     "Bahut saare emoji bhejne ki permission"),
    ("🔠 Caps Lock Filter",   "caps",      "CAPS mein likhne ki permission"),
    ("🔁 Duplicate Messages", "duplicate", "Same message baar baar bhejne ki permission"),
    ("✅ Sab Kuch (Full)",     "all",       "Sabhi filters se chhoot — poori freedom"),
]

def is_whitelisted(uid: int, feature: str) -> bool:
    perms = whitelist_db.get(uid, set())
    return "all" in perms or feature in perms

def is_role_whitelisted(member: discord.Member, feature: str) -> bool:
    for role in member.roles:
        perms = role_whitelist_db.get(role.id, set())
        if "all" in perms or feature in perms:
            return True
    return False

def is_fully_exempt(member: discord.Member, feature: str) -> bool:
    return is_whitelisted(member.id, feature) or is_role_whitelisted(member, feature)

def is_channel_ignored(guild_id: int, channel_id: int) -> bool:
    return channel_id in ignored_channels_db.get(guild_id, set())

def has_phishing(text: str) -> bool:
    raw = text.lower()
    for domain in PHISHING_DOMAINS:
        if domain in raw:
            return True
    return False

# ═══════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════
def is_global_owner(ctx):
    return ctx.author.name == OWNER_USERNAME

def is_server_owner(ctx):
    return ctx.guild and ctx.author == ctx.guild.owner

def is_owner(ctx):
    return is_global_owner(ctx) or is_server_owner(ctx)

def is_mod(ctx):
    return (
        is_global_owner(ctx)
        or is_server_owner(ctx)
        or ctx.author.guild_permissions.manage_messages
        or ctx.author.guild_permissions.kick_members
    )

async def get_log(guild):
    return discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)

async def log_action(guild, action, user, reason, extra=""):
    ch = await get_log(guild)
    if not ch:
        return
    colors = {"Ban": discord.Color.dark_red(), "Kick": discord.Color.orange(),
               "Timeout": discord.Color.red(), "Warn": discord.Color.yellow(),
               "Unban": discord.Color.green()}
    color = colors.get(action.split()[0], discord.Color.greyple())
    embed = discord.Embed(title=f"🛡️ {action}", color=color,
                          timestamp=datetime.datetime.utcnow())
    embed.add_field(name="User",   value=f"{user} (`{user.id}`)", inline=False)
    embed.add_field(name="Reason", value=reason,                  inline=False)
    if extra:
        embed.add_field(name="Info", value=extra, inline=False)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text="GOLU 999 Security")
    await ch.send(embed=embed)

async def punish(message, reason, minutes=BAD_TIMEOUT_MINUTES, delete=True):
    if delete:
        try:
            await message.delete()
        except:
            pass
    try:
        await message.author.timeout(datetime.timedelta(minutes=minutes), reason=reason)
        await log_action(message.guild, "Timeout", message.author, reason,
                         f"Duration: {minutes} minute(s)")
        try:
            await message.author.send(
                f"⚠️ **{message.guild.name}** mein timeout hua!\n"
                f"**Wajah:** {reason}\n**Duration:** {minutes} minute(s)"
            )
        except:
            pass
    except:
        pass

def count_emojis(text):
    pattern = re.compile(
        "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F9FF\U0001FA00-\U0001FA9F"
        "\u2600-\u26FF\u2700-\u27BF\U00010000-\U0010ffff]+",
        flags=re.UNICODE)
    return len(pattern.findall(text))

def starts_with_hoist(name):
    return name and name[0] in "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"

def has_repeated_chars(text, limit=20):
    return bool(re.search(rf'(.)\1{{{limit},}}', text))

async def get_mute_role(guild):
    if guild.id in muted_roles:
        return muted_roles[guild.id]
    role = discord.utils.get(guild.roles, name="Muted")
    if not role:
        try:
            role = await guild.create_role(name="Muted")
            for ch in guild.channels:
                try:
                    await ch.set_permissions(role, send_messages=False,
                                             speak=False, add_reactions=False)
                except:
                    pass
        except:
            return None
    muted_roles[guild.id] = role
    return role

# ═══════════════════════════════════════════════
#  WHITELIST UI — Interactive Select Menu
# ═══════════════════════════════════════════════
class WhitelistSelect(discord.ui.Select):
    def __init__(self, target: discord.Member):
        self.target = target
        options = [
            discord.SelectOption(
                label=label,
                value=value,
                description=desc,
                emoji=label.split()[0],
                default=value in whitelist_db.get(target.id, set())
            )
            for label, value, desc in WHITELIST_OPTIONS
        ]
        super().__init__(
            placeholder="Jo permission deni hai wo sab select karo...",
            min_values=0,
            max_values=len(options),
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        selected = set(self.values)
        uid = self.target.id
        whitelist_db[uid] = selected

        if not selected:
            embed = discord.Embed(
                title="🗑️ Whitelist Removed",
                description=f"**{self.target.mention}** ki saari whitelist permissions hata di gayi.",
                color=discord.Color.red()
            )
        else:
            lines = []
            for label, value, _ in WHITELIST_OPTIONS:
                tick = "✅" if value in selected else "❌"
                lines.append(f"{tick} {label}")
            embed = discord.Embed(
                title=f"✅ Whitelist Updated — {self.target.display_name}",
                description="\n".join(lines),
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=self.target.display_avatar.url)
        embed.set_footer(text="GOLU 999 Whitelist System")
        await interaction.response.edit_message(embed=embed, view=None)


class WhitelistView(discord.ui.View):
    def __init__(self, target: discord.Member):
        super().__init__(timeout=60)
        self.add_item(WhitelistSelect(target))

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True


# ═══════════════════════════════════════════════
#  ON READY
# ═══════════════════════════════════════════════
@bot.event
async def on_ready():
    print(f'🔥 GOLU 999 IS LIVE! — {bot.user}')
    print(f'   Bot ID: {bot.user.id}')
    print(f'   Invite: https://discord.com/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot')
    print(f'   {len(bot.guilds)} server(s) active')
    await bot.change_presence(
        activity=discord.Activity(type=discord.ActivityType.watching,
                                  name="🛡️ Server Security | !help"))
    for guild in bot.guilds:
        try:
            invites = await guild.invites()
            guild_invites[guild.id] = {inv.code: inv for inv in invites}
            invite_uses.update({inv.code: inv.uses for inv in invites})
        except:
            pass

@bot.event
async def on_invite_create(invite):
    guild_invites.setdefault(invite.guild.id, {})[invite.code] = invite
    invite_uses[invite.code] = invite.uses

@bot.event
async def on_invite_delete(invite):
    guild_invites.get(invite.guild.id, {}).pop(invite.code, None)

# ═══════════════════════════════════════════════
#  ON GUILD JOIN — Block non-admin adds
# ═══════════════════════════════════════════════
@bot.event
async def on_guild_join(guild):
    me = guild.me
    has_admin = me.guild_permissions.administrator

    if not has_admin:
        owner = guild.owner
        try:
            await owner.send(
                f"❌ **GOLU 999 ko {guild.name} se remove kar diya!**\n\n"
                f"**Reason:** Bot sirf tab kaam karta hai jab use **Administrator** permission di jaaye.\n"
                f"Bina Administrator permission ke bot add karna allowed nahi hai.\n\n"
                f"**Sahi tarika:** Bot ko invite karte waqt **Administrator** permission zaroor do."
            )
        except:
            pass
        await guild.leave()
        return

    owner = guild.owner
    try:
        await owner.send(
            f"✅ **GOLU 999 {guild.name} mein join ho gaya!**\n\n"
            f"Tum is server ke owner ho, isliye tum poore bot ko control kar sakte ho.\n"
            f"Commands use karne ke liye `!help` likho.\n\n"
            f"🛡️ Automod, Security, Music, XP — sab kuch active hai!"
        )
    except:
        pass

    log_ch = discord.utils.find(
        lambda c: "log" in c.name.lower() or "mod" in c.name.lower(),
        guild.text_channels
    ) or guild.system_channel or (guild.text_channels[0] if guild.text_channels else None)

    if log_ch:
        embed = discord.Embed(
            title="🔥 GOLU 999 — Active!",
            description=(
                f"**Server Owner:** {owner.mention}\n"
                f"**Total Members:** {guild.member_count}\n\n"
                f"Bot fully active hai! `!help` se commands dekho.\n"
                f"Owner aur is server ke owner dono bot control kar sakte hain."
            ),
            color=discord.Color.green()
        )
        await log_ch.send(embed=embed)


# ═══════════════════════════════════════════════
#  ON MEMBER JOIN
# ═══════════════════════════════════════════════
@bot.event
async def on_member_join(member):
    guild = member.guild
    now   = datetime.datetime.utcnow().timestamp()

    if member.bot:
        try:
            await member.kick(reason="Unauthorized bot")
            await log_action(guild, "Kick (Unauthorized Bot)", member, "Auto-kicked")
        except:
            pass
        return

    age_days = (datetime.datetime.utcnow() - member.created_at.replace(tzinfo=None)).days
    if age_days < NEW_ACCOUNT_DAYS:
        try:
            await member.kick(reason=f"Account too new ({age_days}d)")
            await log_action(guild, "Kick (New Account)", member,
                             f"Account only {age_days} day(s) old")
        except:
            pass
        return

    raid_tracker.append(now)
    while raid_tracker and raid_tracker[0] < now - RAID_TIME_WINDOW:
        raid_tracker.pop(0)
    if len(raid_tracker) >= RAID_JOIN_LIMIT:
        for ch in guild.text_channels:
            try:
                await ch.set_permissions(guild.default_role, send_messages=False)
            except:
                pass
        log_ch = await get_log(guild)
        if log_ch:
            await log_ch.send("🚨 **RAID DETECTED!** Server locked. Use `!unlockdown` to restore.")
        raid_tracker.clear()
        return

    # ─── AUTO-ROLE ───
    rid = auto_role_db.get(guild.id)
    if rid:
        role = guild.get_role(rid)
        if role:
            try:
                await member.add_roles(role)
            except:
                pass

    # ─── AUTO-DEHOIST ───
    if starts_with_hoist(member.display_name):
        try:
            await member.edit(nick="Dehoisted User")
        except:
            pass

    # ─── INVITE TRACKER ───
    inviter_mention = "Unknown"
    try:
        new_invites = await guild.invites()
        new_inv_map = {inv.code: inv for inv in new_invites}
        for code, old_inv in guild_invites.get(guild.id, {}).items():
            new_inv = new_inv_map.get(code)
            if new_inv and new_inv.uses > invite_uses.get(code, old_inv.uses):
                inviter_mention = old_inv.inviter.mention if old_inv.inviter else "Unknown"
                break
        guild_invites[guild.id] = new_inv_map
        invite_uses.update({inv.code: inv.uses for inv in new_invites})
    except:
        pass

    # ─── WELCOME EMBED ───
    wch = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL)
    if wch:
        embed = discord.Embed(
            title="👋 Welcome!",
            description=(
                f"{member.mention} ne **{guild.name}** join kiya!\n"
                f"Tum **#{guild.member_count}** member ho!\n"
                f"**Invited by:** {inviter_mention}"
            ),
            color=discord.Color.green(),
            timestamp=datetime.datetime.utcnow())
        embed.set_thumbnail(url=member.display_avatar.url)
        await wch.send(embed=embed)

    # ─── JOIN DM ───
    dm_msg = join_dm_db.get(guild.id)
    if dm_msg:
        try:
            await member.send(
                f"**{guild.name}** mein aapka swagat hai! 🎉\n\n{dm_msg}"
            )
        except:
            pass

@bot.event
async def on_member_remove(member):
    gch = discord.utils.get(member.guild.text_channels, name=GOODBYE_CHANNEL)
    if gch:
        embed = discord.Embed(
            title="👋 Goodbye!",
            description=f"**{member}** chala gaya. Ab **{member.guild.member_count}** members hain.",
            color=discord.Color.red())
        embed.set_thumbnail(url=member.display_avatar.url)
        await gch.send(embed=embed)

@bot.event
async def on_member_update(before, after):
    if before.display_name != after.display_name and starts_with_hoist(after.display_name):
        try:
            await after.edit(nick="Dehoisted User")
        except:
            pass

# ═══════════════════════════════════════════════
#  MAIN MESSAGE HANDLER (AUTOMOD + XP)
# ═══════════════════════════════════════════════
@bot.event
async def on_message(message):
    is_exempt = (
        message.author.bot
        or message.author.name == OWNER_USERNAME
        or (message.guild and message.author == message.guild.owner)
    )
    if is_exempt:
        await bot.process_commands(message)
        return

    content = message.content
    raw     = content.lower()
    now     = datetime.datetime.utcnow().timestamp()
    uid     = message.author.id
    member  = message.author
    guild   = message.guild

    # ─── SKIP IGNORED CHANNELS ───
    if guild and is_channel_ignored(guild.id, message.channel.id):
        await bot.process_commands(message)
        return

    if message.mentions:
        ghost_ping_cache[message.id] = (member, list(message.mentions))

    # ─── 0. ANTI-PHISHING (Highest Priority) ───
    if has_phishing(raw):
        await punish(message, "⚠️ Phishing/Scam link detect hua! Ban hoga!", minutes=60)
        try:
            await member.ban(reason="Anti-Phishing: Scam link sent")
            await log_action(guild, "Ban (Anti-Phishing)", member,
                             "Scam/Phishing link bheja")
        except:
            pass
        return

    # ─── 1. GALI FILTER (Ultra Strict — 1 min timeout) ───
    if not is_fully_exempt(member, "gali") and has_bad_word(content):
        await punish(message, "Gali dena mana hai! 🤬", minutes=BAD_TIMEOUT_MINUTES)
        return

    # ─── 2. LINKS + DISCORD INVITES ───
    if not is_fully_exempt(member, "links") and re.search(r'https?://|discord\.gg/|discord\.com/invite/', raw):
        await punish(message, "Link/Invite bhejne mana hai!", minutes=5)
        return

    # ─── 3. MASS MENTIONS ───
    total_mentions = len(message.mentions) + len(message.role_mentions)
    if not is_fully_exempt(member, "mentions") and total_mentions > MENTION_LIMIT:
        await punish(message, f"Mass mention ({total_mentions} pings) mana hai!", minutes=10)
        return

    # ─── 3b. @EVERYONE / @HERE ABUSE ───
    if not member.guild_permissions.mention_everyone:
        if "@everyone" in content or "@here" in content:
            await punish(message, "@everyone/@here ping karna mana hai!", minutes=10)
            return

    # ─── 4. EMOJI SPAM ───
    if not is_fully_exempt(member, "emoji") and count_emojis(content) > EMOJI_LIMIT:
        await punish(message, "Emoji spam mana hai!", minutes=2)
        return

    # ─── 4b. STICKER SPAM ───
    if message.stickers:
        sticker_tracker[uid].append(now)
        sticker_tracker[uid] = [t for t in sticker_tracker[uid] if t > now - SPAM_TIME_WINDOW]
        if len(sticker_tracker[uid]) > ATTACH_LIMIT:
            await punish(message, "Sticker spam mana hai!", minutes=2)
            sticker_tracker[uid].clear()
            return

    # ─── 4c. ATTACHMENT SPAM ───
    if message.attachments:
        attach_tracker[uid].append(now)
        attach_tracker[uid] = [t for t in attach_tracker[uid] if t > now - SPAM_TIME_WINDOW]
        if len(attach_tracker[uid]) > ATTACH_LIMIT:
            await punish(message, "File/Image spam mana hai!", minutes=5)
            attach_tracker[uid].clear()
            return

    # ─── 5. CAPS SPAM ───
    if not is_fully_exempt(member, "caps") and len(content) >= CAPS_MIN_LENGTH:
        letters = [c for c in content if c.isalpha()]
        if letters:
            caps_pct = sum(1 for c in letters if c.isupper()) / len(letters) * 100
            if caps_pct >= CAPS_THRESHOLD:
                try:
                    await message.delete()
                except:
                    pass
                return

    # ─── 6. ANTI-SPAM ───
    if not is_fully_exempt(member, "spam"):
        spam_tracker[uid].append(now)
        spam_tracker[uid] = [t for t in spam_tracker[uid] if t > now - SPAM_TIME_WINDOW]
        if len(spam_tracker[uid]) > SPAM_MSG_LIMIT:
            await punish(message, "Spam mana hai!", minutes=5)
            spam_tracker[uid].clear()
            return

    # ─── 7. ZALGO / UNICODE ───
    if re.search(r'[\u0300-\u036f\u0489]{3,}', content):
        await punish(message, "Zalgo/Unicode text mana hai!", minutes=5)
        return

    # ─── 8. REPEATED CHARS ───
    if has_repeated_chars(content, REPEAT_CHAR_LIMIT):
        try:
            await message.delete()
        except:
            pass
        return

    # ─── 9. DUPLICATE MESSAGE ───
    if not is_fully_exempt(member, "duplicate"):
        if last_messages[uid] == content.strip() and len(content.strip()) > 3:
            await punish(message, "Duplicate message spam!", minutes=2)
            last_messages[uid] = ""
            return
    last_messages[uid] = content.strip()

    # ─── XP SYSTEM ───
    await add_xp(message)

    await bot.process_commands(message)

# ─── Edit / Delete Logs ───
@bot.event
async def on_message_edit(before, after):
    if before.author.bot or before.content == after.content:
        return
    # Re-check bad words in edited message
    if has_bad_word(after.content):
        await punish(after, "Edited message mein gali!", minutes=BAD_TIMEOUT_MINUTES)
        return
    ch = await get_log(before.guild)
    if ch:
        embed = discord.Embed(title="✏️ Message Edited", color=discord.Color.blurple(),
                              timestamp=datetime.datetime.utcnow())
        embed.add_field(name="User",    value=str(before.author), inline=False)
        embed.add_field(name="Before",  value=before.content[:1000] or "—", inline=False)
        embed.add_field(name="After",   value=after.content[:1000]  or "—", inline=False)
        embed.add_field(name="Channel", value=before.channel.mention, inline=False)
        await ch.send(embed=embed)

@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return
    ch = await get_log(message.guild)
    if ch:
        embed = discord.Embed(title="🗑️ Message Deleted", color=discord.Color.red(),
                              timestamp=datetime.datetime.utcnow())
        embed.add_field(name="User",    value=str(message.author), inline=False)
        embed.add_field(name="Content", value=message.content[:1000] or "—", inline=False)
        embed.add_field(name="Channel", value=message.channel.mention, inline=False)
        await ch.send(embed=embed)
    if message.id in ghost_ping_cache:
        author, mentions = ghost_ping_cache.pop(message.id)
        names = ", ".join(m.display_name for m in mentions if not m.bot)
        if names and ch:
            embed = discord.Embed(title="👻 Ghost Ping Detected",
                                  description=f"**{author}** ne ghost ping kiya: {names}",
                                  color=discord.Color.dark_purple())
            await ch.send(embed=embed)

# ─── Voice Log ───
@bot.event
async def on_voice_state_update(member, before, after):
    ch = await get_log(member.guild)
    if not ch:
        return
    if before.channel is None and after.channel:
        await ch.send(f"🎙️ **{member}** joined: **{after.channel.name}**")
    elif before.channel and after.channel is None:
        await ch.send(f"🔇 **{member}** left: **{before.channel.name}**")

# ─── Anti-Nuke ───
@bot.event
async def on_guild_channel_delete(channel):
    guild = channel.guild
    now   = datetime.datetime.utcnow().timestamp()
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
        uid = entry.user.id
        nuke_tracker[uid].append(now)
        nuke_tracker[uid] = [t for t in nuke_tracker[uid] if t > now - NUKE_TIME_WINDOW]
        if len(nuke_tracker[uid]) >= NUKE_ACTION_LIMIT:
            try:
                m = guild.get_member(uid)
                if m and not m.guild_permissions.administrator:
                    await m.ban(reason="Anti-Nuke: Mass channel delete")
            except:
                pass
            nuke_tracker[uid].clear()

@bot.event
async def on_guild_role_delete(role):
    guild = role.guild
    now   = datetime.datetime.utcnow().timestamp()
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.role_delete):
        uid = entry.user.id
        nuke_tracker[uid].append(now)
        nuke_tracker[uid] = [t for t in nuke_tracker[uid] if t > now - NUKE_TIME_WINDOW]
        if len(nuke_tracker[uid]) >= NUKE_ACTION_LIMIT:
            try:
                m = guild.get_member(uid)
                if m and not m.guild_permissions.administrator:
                    await m.ban(reason="Anti-Nuke: Mass role delete")
                    await log_action(guild, "Ban (Anti-Nuke Role Delete)", m,
                                     "Mass role delete kiya")
            except:
                pass
            nuke_tracker[uid].clear()

@bot.event
async def on_guild_member_update(before, after):
    guild = after.guild
    now   = datetime.datetime.utcnow().timestamp()
    if len(after.roles) < len(before.roles):
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.member_role_update):
            uid = entry.user.id
            if uid == bot.user.id:
                return
            nuke_tracker[uid].append(now)
            nuke_tracker[uid] = [t for t in nuke_tracker[uid] if t > now - NUKE_TIME_WINDOW]
            if len(nuke_tracker[uid]) >= NUKE_ACTION_LIMIT + 2:
                try:
                    m = guild.get_member(uid)
                    if m and not m.guild_permissions.administrator:
                        await m.ban(reason="Anti-Nuke: Mass role strip")
                        await log_action(guild, "Ban (Anti-Nuke Role Strip)", m,
                                         "Mass role strip kiya")
                except:
                    pass
                nuke_tracker[uid].clear()

@bot.event
async def on_webhooks_update(channel):
    guild = channel.guild
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.webhook_create):
        log_ch = await get_log(guild)
        if log_ch:
            embed = discord.Embed(
                title="🔗 Webhook Created",
                description=f"Channel: {channel.mention}\nBy: {entry.user.mention}",
                color=discord.Color.orange()
            )
            await log_ch.send(embed=embed)

@bot.event
async def on_member_ban(guild, user):
    await log_action(guild, "Ban", user, "Manual ban")

@bot.event
async def on_member_unban(guild, user):
    await log_action(guild, "Unban", user, "Manual unban")

# ═══════════════════════════════════════════════
#  🎵 MUSIC COMMANDS
# ═══════════════════════════════════════════════
@bot.command(aliases=['j'])
async def join(ctx):
    if not ctx.author.voice:
        await ctx.send("❌ Pehle voice channel mein jao!"); return
    vc = ctx.voice_client
    if vc:
        await vc.move_to(ctx.author.voice.channel)
    else:
        await ctx.author.voice.channel.connect()
    await ctx.send(f"✅ **{ctx.author.voice.channel.name}** mein join kiya!")

@bot.command(aliases=['p'])
async def play(ctx, *, query):
    if not ctx.author.voice:
        await ctx.send("❌ Pehle voice channel mein jao!"); return
    if not ctx.voice_client:
        await ctx.author.voice.channel.connect()
    async with ctx.typing():
        try:
            url, title = await get_audio_url(query)
        except Exception as e:
            await ctx.send(f"❌ Song nahi mila: {e}"); return
        gid = ctx.guild.id
        if ctx.voice_client.is_playing():
            music_queues[gid].append((url, title))
            embed = discord.Embed(title="📋 Queue mein add kiya",
                                  description=f"**{title}**\nPosition: #{len(music_queues[gid])}",
                                  color=discord.Color.blurple())
            await ctx.send(embed=embed)
        else:
            music_queues[gid].insert(0, (url, title))
            await play_next(ctx)

@bot.command(aliases=['s'])
async def skip(ctx):
    vc = ctx.voice_client
    if vc and vc.is_playing():
        vc.stop()
        await ctx.send("⏭️ Skip kiya!")
    else:
        await ctx.send("❌ Kuch chal nahi raha.")

@bot.command()
async def stop(ctx):
    vc = ctx.voice_client
    if vc:
        music_queues[ctx.guild.id].clear()
        vc.stop()
        await vc.disconnect()
        await ctx.send("⏹️ Music band kiya aur leave kiya.")

@bot.command()
async def pause(ctx):
    vc = ctx.voice_client
    if vc and vc.is_playing():
        vc.pause()
        await ctx.send("⏸️ Paused!")

@bot.command()
async def resume(ctx):
    vc = ctx.voice_client
    if vc and vc.is_paused():
        vc.resume()
        await ctx.send("▶️ Resume kiya!")

@bot.command(aliases=['np'])
async def nowplaying(ctx):
    gid = ctx.guild.id
    title = now_playing.get(gid)
    if title:
        embed = discord.Embed(title="🎵 Ab chal raha hai",
                              description=f"**{title}**",
                              color=discord.Color.green())
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ Kuch nahi chal raha.")

@bot.command(aliases=['q'])
async def queue(ctx):
    gid = ctx.guild.id
    q = music_queues[gid]
    if not q:
        await ctx.send("📋 Queue khaali hai."); return
    embed = discord.Embed(title="📋 Music Queue", color=discord.Color.blurple())
    for i, (url, title) in enumerate(q[:10], 1):
        embed.add_field(name=f"#{i}", value=title, inline=False)
    if len(q) > 10:
        embed.set_footer(text=f"...aur {len(q)-10} songs")
    await ctx.send(embed=embed)

@bot.command()
async def volume(ctx, vol: int):
    vc = ctx.voice_client
    if not vc:
        await ctx.send("❌ Bot voice mein nahi hai."); return
    if not 1 <= vol <= 100:
        await ctx.send("❌ Volume 1-100 ke beech hona chahiye."); return
    if vc.source:
        vc.source.volume = vol / 100
    await ctx.send(f"🔊 Volume {vol}% ho gaya.")

@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        music_queues[ctx.guild.id].clear()
        await ctx.voice_client.disconnect()
        await ctx.send("👋 Voice se leave kiya.")

# ═══════════════════════════════════════════════
#  ⭐ MEE6-STYLE LEVELING COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def rank(ctx, member: discord.Member = None):
    member = member or ctx.author
    uid    = member.id
    data   = xp_data[uid]
    lvl    = data["level"]
    xp     = data["xp"]
    needed = xp_for_level(lvl)

    # Rank position
    sorted_users = sorted(xp_data.items(), key=lambda x: (x[1]["level"], x[1]["xp"]), reverse=True)
    rank_pos = next((i + 1 for i, (u, _) in enumerate(sorted_users) if u == uid), "?")

    embed = discord.Embed(title=f"⭐ {member.display_name} ka Rank",
                          color=discord.Color.gold())
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Rank",     value=f"#{rank_pos}",       inline=True)
    embed.add_field(name="Level",    value=str(lvl),              inline=True)
    embed.add_field(name="Messages", value=str(data["messages"]), inline=True)

    bar_filled = int((xp / needed) * 20) if needed else 0
    bar = "█" * bar_filled + "░" * (20 - bar_filled)
    embed.add_field(name=f"XP  [{xp}/{needed}]", value=f"`{bar}`", inline=False)
    await ctx.send(embed=embed)

@bot.command(aliases=['lb'])
async def leaderboard(ctx):
    sorted_users = sorted(xp_data.items(),
                          key=lambda x: (x[1]["level"], x[1]["xp"]),
                          reverse=True)[:10]
    embed = discord.Embed(title="🏆 Leaderboard — Top 10",
                          color=discord.Color.gold())
    medals = ["🥇", "🥈", "🥉"]
    for i, (uid, data) in enumerate(sorted_users):
        try:
            user = await bot.fetch_user(uid)
            name = user.display_name
        except:
            name = f"User {uid}"
        medal = medals[i] if i < 3 else f"#{i+1}"
        embed.add_field(
            name=f"{medal}  {name}",
            value=f"Level **{data['level']}** · {data['xp']} XP · {data['messages']} msgs",
            inline=False)
    await ctx.send(embed=embed)

# ═══════════════════════════════════════════════
#  ⚔️ MODERATION COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def ban(ctx, member: discord.Member, *, reason="No reason given"):
    if not is_mod(ctx): return
    try:
        await member.send(f"🔨 **{ctx.guild.name}** se ban hua!\nWajah: {reason}")
    except: pass
    await member.ban(reason=reason)
    await log_action(ctx.guild, "Ban", member, reason)
    await ctx.send(f"✅ **{member}** ban ho gaya.")

@bot.command()
async def unban(ctx, user_id: int):
    if not is_mod(ctx): return
    try:
        user = await bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await ctx.send(f"✅ **{user}** unban ho gaya.")
    except:
        await ctx.send("❌ User nahi mila ya ban nahi hai.")

@bot.command()
async def kick(ctx, member: discord.Member, *, reason="No reason given"):
    if not is_mod(ctx): return
    try:
        await member.send(f"👢 **{ctx.guild.name}** se kick hua!\nWajah: {reason}")
    except: pass
    await member.kick(reason=reason)
    await log_action(ctx.guild, "Kick", member, reason)
    await ctx.send(f"✅ **{member}** kick ho gaya.")

@bot.command(name="timeout")
async def timeout_cmd(ctx, member: discord.Member, minutes: float = 10, *, reason="No reason"):
    if not is_mod(ctx): return
    await member.timeout(datetime.timedelta(minutes=minutes), reason=reason)
    await log_action(ctx.guild, "Timeout", member, reason, f"{minutes} min")
    await ctx.send(f"⏱️ **{member}** ko {minutes} min ka timeout mila.")

@bot.command()
async def untimeout(ctx, member: discord.Member):
    if not is_mod(ctx): return
    await member.timeout(None)
    await ctx.send(f"✅ **{member}** ka timeout hata diya.")

@bot.command()
async def mute(ctx, member: discord.Member, minutes: int = 0):
    if not is_mod(ctx): return
    role = await get_mute_role(ctx.guild)
    if not role:
        await ctx.send("❌ Muted role create nahi hua."); return
    await member.add_roles(role)
    await ctx.send(f"🔇 **{member}** mute ho gaya" + (f" {minutes} min ke liye." if minutes else "."))
    if minutes > 0:
        async def auto_unmute():
            await asyncio.sleep(minutes * 60)
            await member.remove_roles(role)
        bot.loop.create_task(auto_unmute())

@bot.command()
async def unmute(ctx, member: discord.Member):
    if not is_mod(ctx): return
    role = discord.utils.get(ctx.guild.roles, name="Muted")
    if role and role in member.roles:
        await member.remove_roles(role)
        await ctx.send(f"✅ **{member}** unmute ho gaya.")

@bot.command()
async def warn(ctx, member: discord.Member, *, reason="No reason given"):
    if not is_mod(ctx): return
    warn_db[member.id].append({"reason": reason, "time": str(datetime.datetime.utcnow())[:10]})
    count = len(warn_db[member.id])
    await log_action(ctx.guild, f"Warn #{count}", member, reason)
    await ctx.send(f"⚠️ **{member}** ko warning #{count} mili. Wajah: {reason}")
    if count >= WARN_BAN_THRESHOLD:
        try:
            await member.ban(reason=f"Auto-Ban: {count} warnings")
            warn_db[member.id] = []
            await ctx.send(f"🔨 **{member}** ko {count} warnings ke baad AUTO-BAN hua!")
        except:
            pass
    elif count >= WARN_KICK_THRESHOLD:
        try:
            await member.kick(reason=f"Auto-Kick: {count} warnings")
            await ctx.send(f"👢 **{member}** ko {count} warnings ke baad AUTO-KICK hua!")
        except:
            pass

@bot.command()
async def warns(ctx, member: discord.Member):
    if not is_mod(ctx): return
    w = warn_db.get(member.id, [])
    if not w:
        await ctx.send(f"✅ **{member}** ki koi warning nahi."); return
    embed = discord.Embed(title=f"⚠️ {member} ki Warnings", color=discord.Color.yellow())
    for i, e in enumerate(w, 1):
        embed.add_field(name=f"#{i} — {e['time']}", value=e['reason'], inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def clearwarns(ctx, member: discord.Member):
    if not is_mod(ctx): return
    warn_db[member.id] = []
    await ctx.send(f"✅ **{member}** ki warnings clear ho gayi.")

@bot.command()
async def tempban(ctx, member: discord.Member, minutes: int = 10, *, reason="Temp ban"):
    if not is_mod(ctx): return
    await member.ban(reason=f"Temp ban ({minutes}m): {reason}")
    await ctx.send(f"🔨 **{member}** ko {minutes} min ka tempban mila.")
    async def auto_unban():
        await asyncio.sleep(minutes * 60)
        try:
            await ctx.guild.unban(member)
            await ctx.send(f"✅ **{member}** ka tempban khatam, unban ho gaya.")
        except: pass
    bot.loop.create_task(auto_unban())

@bot.command()
async def purge(ctx, amount: int = 10):
    if not is_mod(ctx): return
    deleted = await ctx.channel.purge(limit=amount)
    m = await ctx.send(f"🗑️ {len(deleted)} messages delete kiye.")
    await asyncio.sleep(3)
    await m.delete()

@bot.command()
async def slowmode(ctx, seconds: int = 0):
    if not is_mod(ctx): return
    await ctx.channel.edit(slowmode_delay=seconds)
    await ctx.send(f"⏱️ Slowmode {seconds}s." if seconds else "⏱️ Slowmode off.")

@bot.command()
async def lock(ctx, channel: discord.TextChannel = None):
    if not is_mod(ctx): return
    channel = channel or ctx.channel
    await channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send(f"🔒 {channel.mention} lock ho gaya.")

@bot.command()
async def unlock(ctx, channel: discord.TextChannel = None):
    if not is_mod(ctx): return
    channel = channel or ctx.channel
    await channel.set_permissions(ctx.guild.default_role, send_messages=True)
    await ctx.send(f"🔓 {channel.mention} unlock ho gaya.")

@bot.command()
async def lockdown(ctx):
    if not is_mod(ctx): return
    for ch in ctx.guild.text_channels:
        try:
            await ch.set_permissions(ctx.guild.default_role, send_messages=False)
        except: pass
    await ctx.send("🔒 **Poora server lock ho gaya!** `!unlockdown` se unlock karo.")

@bot.command()
async def unlockdown(ctx):
    if not is_mod(ctx): return
    for ch in ctx.guild.text_channels:
        try:
            await ch.set_permissions(ctx.guild.default_role, send_messages=True)
        except: pass
    await ctx.send("🔓 **Server unlock ho gaya!**")

@bot.command()
async def nick(ctx, member: discord.Member, *, name):
    if not is_mod(ctx): return
    await member.edit(nick=name)
    await ctx.send(f"✅ Nickname set: **{name}**")

@bot.command()
async def dehoist(ctx, member: discord.Member):
    if not is_mod(ctx): return
    await member.edit(nick="Dehoisted User")
    await ctx.send(f"✅ **{member}** dehoist ho gaya.")

# ═══════════════════════════════════════════════
#  🔧 UTILITY COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def userinfo(ctx, member: discord.Member = None):
    member = member or ctx.author
    roles  = [r.mention for r in member.roles if r.name != "@everyone"]
    embed  = discord.Embed(title=f"👤 {member}", color=member.color,
                           timestamp=datetime.datetime.utcnow())
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="ID",       value=member.id,                         inline=True)
    embed.add_field(name="Nickname", value=member.nick or "—",                inline=True)
    embed.add_field(name="Bot?",     value="Haan" if member.bot else "Nahi",  inline=True)
    embed.add_field(name="Join",     value=member.joined_at.strftime("%d/%m/%Y"),  inline=True)
    embed.add_field(name="Account",  value=member.created_at.strftime("%d/%m/%Y"), inline=True)
    embed.add_field(name="Warnings", value=str(len(warn_db.get(member.id,[]))),    inline=True)
    embed.add_field(name=f"Roles ({len(roles)})", value=" ".join(roles) or "None", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def serverinfo(ctx):
    g = ctx.guild
    embed = discord.Embed(title=f"🌐 {g.name}", color=discord.Color.blurple(),
                          timestamp=datetime.datetime.utcnow())
    if g.icon:
        embed.set_thumbnail(url=g.icon.url)
    embed.add_field(name="ID",      value=g.id,                         inline=True)
    embed.add_field(name="Owner",   value=str(g.owner),                 inline=True)
    embed.add_field(name="Members", value=g.member_count,               inline=True)
    embed.add_field(name="Channels",value=len(g.channels),              inline=True)
    embed.add_field(name="Roles",   value=len(g.roles),                 inline=True)
    embed.add_field(name="Bana",    value=g.created_at.strftime("%d/%m/%Y"), inline=True)
    await ctx.send(embed=embed)

@bot.command()
async def avatar(ctx, member: discord.Member = None):
    member = member or ctx.author
    embed  = discord.Embed(title=f"🖼️ {member.display_name} ka Avatar",
                           color=discord.Color.blue())
    embed.set_image(url=member.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command()
async def invite(ctx):
    link = f"https://discord.com/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot"
    embed = discord.Embed(
        title="🔗 GOLU 999 — Invite Link",
        description=f"[**Yahan click karo — Bot Invite**]({link})\n\n"
                    f"⚠️ **Dhyan raho:** Bot ko **Administrator** permission zaroor dena,\n"
                    f"warna bot join hote hi server chhod dega!",
        color=discord.Color.blurple()
    )
    embed.set_footer(text="GOLU 999 | !setup se sab security ek baar mein ON karo")
    await ctx.send(embed=embed)

@bot.command()
async def ping(ctx):
    await ctx.send(f"🏓 Pong! **{round(bot.latency * 1000)}ms**")

@bot.command()
async def setup(ctx):
    if not is_owner(ctx):
        await ctx.send("❌ Sirf owner `!setup` kar sakta hai."); return

    guild = ctx.guild
    msg = await ctx.send("⏳ **GOLU 999 Setup shuru ho raha hai...** Thoda wait karo!")
    done = []
    failed = []

    # ─── 1. mod-logs channel ───
    log_ch = discord.utils.get(guild.text_channels, name="mod-logs")
    if not log_ch:
        try:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            log_ch = await guild.create_text_channel("mod-logs", overwrites=overwrites,
                                                      topic="🛡️ GOLU 999 Mod Logs")
            done.append("✅ #mod-logs channel banaya")
        except:
            failed.append("❌ #mod-logs nahi ban saka")
    else:
        done.append("✅ #mod-logs pehle se hai")

    # ─── 2. welcome channel ───
    if not discord.utils.get(guild.text_channels, name="welcome"):
        try:
            await guild.create_text_channel("welcome", topic="👋 Welcome new members!")
            done.append("✅ #welcome channel banaya")
        except:
            failed.append("❌ #welcome nahi ban saka")
    else:
        done.append("✅ #welcome pehle se hai")

    # ─── 3. goodbye channel ───
    if not discord.utils.get(guild.text_channels, name="goodbye"):
        try:
            await guild.create_text_channel("goodbye", topic="👋 Goodbye messages")
            done.append("✅ #goodbye channel banaya")
        except:
            failed.append("❌ #goodbye nahi ban saka")
    else:
        done.append("✅ #goodbye pehle se hai")

    # ─── 4. Muted role ───
    muted = discord.utils.get(guild.roles, name="Muted")
    if not muted:
        try:
            muted = await guild.create_role(name="Muted", color=discord.Color.dark_gray(),
                                             reason="GOLU 999 Setup")
            for ch in guild.channels:
                try:
                    await ch.set_permissions(muted, send_messages=False,
                                             speak=False, add_reactions=False)
                except:
                    pass
            muted_roles[guild.id] = muted
            done.append("✅ Muted role banaya + sabhi channels mein apply kiya")
        except:
            failed.append("❌ Muted role nahi ban saka")
    else:
        muted_roles[guild.id] = muted
        done.append("✅ Muted role pehle se hai")

    # ─── 5. Member auto-role ───
    member_role = discord.utils.get(guild.roles, name="Member")
    if not member_role:
        try:
            member_role = await guild.create_role(name="Member", color=discord.Color.blue(),
                                                   reason="GOLU 999 Setup Auto-Role")
            done.append("✅ Member role banaya")
        except:
            failed.append("❌ Member role nahi ban saka")
            member_role = None
    else:
        done.append("✅ Member role pehle se hai")

    if member_role:
        auto_role_db[guild.id] = member_role.id
        done.append("✅ Auto-role set: @Member (naye log join karenge toh milega)")

    # ─── 6. Security summary ───
    all_results = "\n".join(done + failed)
    embed = discord.Embed(
        title="🔥 GOLU 999 — Setup Complete!",
        description=all_results,
        color=discord.Color.green() if not failed else discord.Color.orange(),
        timestamp=datetime.datetime.utcnow()
    )
    embed.add_field(name="🛡️ Auto-Active Protections", value=(
        "✅ Anti-Phishing (auto-ban)\n"
        "✅ Gali Filter (Hindi+English)\n"
        "✅ Anti-Spam · Anti-Raid · Anti-Nuke\n"
        "✅ Link/Invite Block\n"
        "✅ @everyone/@here Block\n"
        "✅ Mass Mention · Emoji · Sticker · File Spam\n"
        "✅ Caps · Zalgo · Duplicate Msg\n"
        "✅ Ghost Ping · Dehoist · New Account Filter\n"
        "✅ Anti-Bot Kick · Invite Tracker\n"
        "✅ Edit/Delete/Voice Logs"
    ), inline=False)
    embed.add_field(name="📋 Next Steps (Optional)", value=(
        "`!joindm set <message>` — Naye members ko rules DM karo\n"
        "`!ignorechannel #channel` — Kisi channel ko filter se exempt karo\n"
        "`!whitelist @user` — Kisi trusted user ko bypass do\n"
        "`!rolwhitelist @role` — Poori role ko bypass do\n"
        "`!warnthreshold 3 5` — Custom kick/ban thresholds\n"
        "`!security` — Poora status dekho"
    ), inline=False)
    embed.set_footer(text="GOLU 999 | Sab kuch ready hai! 🚀")
    await msg.edit(content=None, embed=embed)

    if log_ch:
        await log_ch.send(embed=discord.Embed(
            title="🛡️ GOLU 999 Setup Complete",
            description=f"Setup kiya: {ctx.author.mention}\nSab protections active hain!",
            color=discord.Color.green()
        ))

@bot.command()
async def status(ctx):
    embed = discord.Embed(title="🛡️ GOLU 999 — Security Status",
                          color=discord.Color.green())
    embed.add_field(name="Bad Word Timeout", value=f"{BAD_TIMEOUT_MINUTES} minute",  inline=True)
    embed.add_field(name="Spam Limit",       value=f"{SPAM_MSG_LIMIT}/{SPAM_TIME_WINDOW}s", inline=True)
    embed.add_field(name="Caps Limit",       value=f"{CAPS_THRESHOLD}%",             inline=True)
    embed.add_field(name="Mention Limit",    value=str(MENTION_LIMIT),               inline=True)
    embed.add_field(name="Emoji Limit",      value=str(EMOJI_LIMIT),                 inline=True)
    embed.add_field(name="New Acc Filter",   value=f"{NEW_ACCOUNT_DAYS} days",       inline=True)
    embed.add_field(name="Anti-Raid",        value=f"{RAID_JOIN_LIMIT}/{RAID_TIME_WINDOW}s", inline=True)
    embed.add_field(name="Gali Words",       value=f"{len(BAD_WORD_SET)} words",     inline=True)
    embed.set_footer(text="GOLU 999 Security Bot")
    await ctx.send(embed=embed)

@bot.command()
async def help(ctx):
    embed = discord.Embed(title="🛡️ GOLU 999 — Help Menu",
                          color=discord.Color.gold())
    embed.add_field(name="🎵 Music", value="""
`!play <song/URL>` · `!skip` · `!stop`
`!pause` · `!resume` · `!queue`
`!nowplaying` · `!volume <1-100>`
`!join` · `!leave`""", inline=False)
    embed.add_field(name="⭐ Leveling", value="""
`!rank [@user]` — XP aur level dekho
`!leaderboard` — Top 10 list""", inline=False)
    embed.add_field(name="⚔️ Moderation", value="""
`!ban` · `!unban` · `!kick`
`!mute` · `!unmute` · `!timeout` · `!untimeout`
`!warn` · `!warns` · `!clearwarns`
`!tempban` · `!purge` · `!slowmode`
`!lock` · `!unlock` · `!lockdown` · `!unlockdown`
`!nick` · `!dehoist`""", inline=False)
    embed.add_field(name="🔧 Utility", value="""
`!userinfo` · `!serverinfo`
`!avatar` · `!ping` · `!status`""", inline=False)
    embed.add_field(name="⚪ User Whitelist (Owner only)", value="""
`!whitelist @user` — User ke liye permission menu kholo
`!unwhitelist @user` — User ki saari permissions hato
`!whitelisted` — Sab whitelisted users dekho
Shortcut: `!wl` · `!unwl` · `!wllist`""", inline=False)
    embed.add_field(name="🎭 Role Whitelist (Owner only)", value="""
`!rolwhitelist @role` — Role ke liye bypass menu kholo
`!rolunwhitelist @role` — Role ki permissions hato
Shortcut: `!rwl` · `!runwl`""", inline=False)
    embed.add_field(name="⚙️ Server Setup (Owner only)", value="""
`!autorole set @role` — Naye members ko auto role do
`!autorole remove` — Auto-role off karo
`!ignorechannel #ch` — Channel automod se exempt karo
`!unignorechannel #ch` — Wapas automod mein lao
`!ignoredchannels` — Ignored channels list
`!joindm set <msg>` — Naye members ko DM bhejo
`!joindm remove` — Join DM off karo
`!warnthreshold <kick> <ban>` — Auto-kick/ban limit
`!security` — Security status panel""", inline=False)
    embed.add_field(name="🤖 Auto-Mod (Always ON)", value="""
✅ Anti-Phishing & Scam Links (auto-ban)
✅ Ultra Gali Filter (Hindi+English, leet speak)
✅ Link/Invite block · ✅ Anti-Spam
✅ @everyone/@here block · ✅ Mass Mention
✅ Emoji/Sticker/File Spam · ✅ Caps spam
✅ Duplicate messages · ✅ Zalgo/Unicode
✅ Anti-Raid (lockdown) · ✅ Anti-Nuke
✅ Anti-Role-Delete · ✅ Anti-Role-Strip
✅ Webhook log · ✅ Ghost ping detect
✅ Dehoist · ✅ New account filter
✅ Anti-bot kick · ✅ Invite Tracker
✅ Edit/Delete/Voice logs""", inline=False)
    embed.set_footer(text="GOLU 999 | Prefix: !")
    await ctx.send(embed=embed)

# ═══════════════════════════════════════════════
#  AUTO-ROLE COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def autorole(ctx, action: str = None, role: discord.Role = None):
    if not is_owner(ctx): return
    if action == "set":
        if not role:
            await ctx.send("❌ Role mention karo. Example: `!autorole set @Member`"); return
        auto_role_db[ctx.guild.id] = role.id
        await ctx.send(f"✅ Auto-role set: **{role.name}** — naye members ko milega.")
    elif action in ("remove", "off"):
        auto_role_db.pop(ctx.guild.id, None)
        await ctx.send("✅ Auto-role remove ho gaya.")
    else:
        rid = auto_role_db.get(ctx.guild.id)
        role = ctx.guild.get_role(rid) if rid else None
        status = f"**{role.name}**" if role else "None (set nahi hai)"
        await ctx.send(f"🔰 Auto-role abhi: {status}\nChange: `!autorole set @role` | `!autorole remove`")

# ═══════════════════════════════════════════════
#  IGNORED CHANNELS COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def ignorechannel(ctx, channel: discord.TextChannel = None):
    if not is_owner(ctx): return
    ch = channel or ctx.channel
    ignored_channels_db.setdefault(ctx.guild.id, set()).add(ch.id)
    await ctx.send(f"✅ {ch.mention} ko automod se ignore kar diya. Yahan koi filter nahi chalega.")

@bot.command()
async def unignorechannel(ctx, channel: discord.TextChannel = None):
    if not is_owner(ctx): return
    ch = channel or ctx.channel
    ignored_channels_db.get(ctx.guild.id, set()).discard(ch.id)
    await ctx.send(f"✅ {ch.mention} ab automod mein wapas aa gaya.")

@bot.command()
async def ignoredchannels(ctx):
    if not is_owner(ctx): return
    ids = ignored_channels_db.get(ctx.guild.id, set())
    if not ids:
        await ctx.send("📋 Koi bhi channel ignore nahi hai."); return
    mentions = " ".join(f"<#{cid}>" for cid in ids)
    await ctx.send(f"📋 **Ignored Channels:** {mentions}")

# ═══════════════════════════════════════════════
#  ROLE WHITELIST COMMANDS (with Select UI)
# ═══════════════════════════════════════════════
class RoleWhitelistSelect(discord.ui.Select):
    def __init__(self, target_role: discord.Role):
        self.target_role = target_role
        options = [
            discord.SelectOption(
                label=label, value=value, description=desc,
                emoji=label.split()[0],
                default=value in role_whitelist_db.get(target_role.id, set())
            )
            for label, value, desc in WHITELIST_OPTIONS
        ]
        super().__init__(
            placeholder="Is role ke liye permissions chuno...",
            min_values=0, max_values=len(options), options=options
        )

    async def callback(self, interaction: discord.Interaction):
        selected = set(self.values)
        role_whitelist_db[self.target_role.id] = selected
        lines = []
        for label, value, _ in WHITELIST_OPTIONS:
            tick = "✅" if value in selected else "❌"
            lines.append(f"{tick} {label}")
        embed = discord.Embed(
            title=f"✅ Role Whitelist — @{self.target_role.name}",
            description="\n".join(lines) if lines else "Koi permission select nahi ki.",
            color=self.target_role.color if selected else discord.Color.red()
        )
        embed.set_footer(text="GOLU 999 Role Whitelist")
        await interaction.response.edit_message(embed=embed, view=None)

class RoleWhitelistView(discord.ui.View):
    def __init__(self, target_role: discord.Role):
        super().__init__(timeout=60)
        self.add_item(RoleWhitelistSelect(target_role))

@bot.command(aliases=['rwl'])
async def rolwhitelist(ctx, role: discord.Role = None):
    if not is_owner(ctx): return
    if not role:
        await ctx.send("❌ Role mention karo. Example: `!rolwhitelist @Trusted`"); return
    current = role_whitelist_db.get(role.id, set())
    lines = []
    for label, value, _ in WHITELIST_OPTIONS:
        tick = "✅" if value in current else "❌"
        lines.append(f"{tick} {label}")
    embed = discord.Embed(
        title=f"⚙️ Role Whitelist — @{role.name}",
        description=f"Is role ke liye automod bypass permissions set karo:\n\n" + "\n".join(lines),
        color=role.color
    )
    embed.set_footer(text="60 seconds mein select karo.")
    await ctx.send(embed=embed, view=RoleWhitelistView(role))

@bot.command(aliases=['runwl'])
async def rolunwhitelist(ctx, role: discord.Role = None):
    if not is_owner(ctx): return
    if not role:
        await ctx.send("❌ Role mention karo."); return
    role_whitelist_db.pop(role.id, None)
    await ctx.send(f"✅ **@{role.name}** ki saari whitelist permissions hata di gayi.")

# ═══════════════════════════════════════════════
#  JOIN DM COMMANDS
# ═══════════════════════════════════════════════
@bot.command()
async def joindm(ctx, action: str = None, *, message: str = None):
    if not is_owner(ctx): return
    if action == "set":
        if not message:
            await ctx.send("❌ Message bhi likho. Example: `!joindm set Rules padhna na bhulo!`"); return
        join_dm_db[ctx.guild.id] = message
        await ctx.send(f"✅ Join DM set ho gaya. Naye members ko ye DM milega:\n> {message}")
    elif action in ("remove", "off"):
        join_dm_db.pop(ctx.guild.id, None)
        await ctx.send("✅ Join DM remove ho gaya.")
    else:
        msg = join_dm_db.get(ctx.guild.id)
        status = f"> {msg}" if msg else "None (set nahi hai)"
        await ctx.send(f"📨 Join DM abhi:\n{status}\nChange: `!joindm set <message>` | `!joindm remove`")

# ═══════════════════════════════════════════════
#  WARN THRESHOLD & SECURITY STATUS
# ═══════════════════════════════════════════════
@bot.command()
async def warnthreshold(ctx, kick: int = None, ban: int = None):
    global WARN_KICK_THRESHOLD, WARN_BAN_THRESHOLD
    if not is_owner(ctx): return
    if kick and ban:
        WARN_KICK_THRESHOLD = kick
        WARN_BAN_THRESHOLD  = ban
        await ctx.send(f"✅ Warn thresholds update ho gaye:\n👢 Kick at: **{kick} warns**\n🔨 Ban at: **{ban} warns**")
    else:
        await ctx.send(
            f"⚙️ **Warn Thresholds:**\n"
            f"👢 Auto-Kick at: **{WARN_KICK_THRESHOLD} warnings**\n"
            f"🔨 Auto-Ban at: **{WARN_BAN_THRESHOLD} warnings**\n\n"
            f"Change: `!warnthreshold <kick_count> <ban_count>`"
        )

@bot.command(aliases=['secstatus'])
async def security(ctx):
    if not is_mod(ctx): return
    rid = auto_role_db.get(ctx.guild.id)
    ar_role = ctx.guild.get_role(rid) if rid else None
    ign_count = len(ignored_channels_db.get(ctx.guild.id, set()))
    rwl_count = len(role_whitelist_db)
    uwl_count = len(whitelist_db)
    dm_set = "✅" if join_dm_db.get(ctx.guild.id) else "❌"

    embed = discord.Embed(
        title="🛡️ GOLU 999 — Security Status",
        color=discord.Color.blurple(),
        timestamp=datetime.datetime.utcnow()
    )
    embed.add_field(name="🔰 Auto-Role",         value=ar_role.name if ar_role else "OFF",               inline=True)
    embed.add_field(name="📨 Join DM",            value=dm_set,                                            inline=True)
    embed.add_field(name="🚫 Ignored Channels",   value=str(ign_count),                                   inline=True)
    embed.add_field(name="👤 User Whitelists",    value=str(uwl_count),                                   inline=True)
    embed.add_field(name="🎭 Role Whitelists",    value=str(rwl_count),                                   inline=True)
    embed.add_field(name="⚠️ Warn → Kick/Ban",   value=f"{WARN_KICK_THRESHOLD} / {WARN_BAN_THRESHOLD}", inline=True)
    embed.add_field(name="🛡️ Active Filters", value=(
        "✅ Anti-Phishing\n✅ Gali Filter\n✅ Anti-Spam\n✅ Anti-Raid\n"
        "✅ Anti-Nuke\n✅ @everyone Block\n✅ Link Block\n✅ Zalgo\n"
        "✅ Caps Filter\n✅ Emoji/Sticker/File Spam\n✅ Ghost Ping\n✅ Dehoist"
    ), inline=False)
    embed.set_footer(text="GOLU 999 Security | !help for all commands")
    await ctx.send(embed=embed)

# ═══════════════════════════════════════════════
#  WHITELIST COMMANDS
# ═══════════════════════════════════════════════
@bot.command(aliases=['wl'])
async def whitelist(ctx, member: discord.Member = None):
    if not is_owner(ctx):
        await ctx.send("❌ Sirf owner whitelist manage kar sakta hai.")
        return
    if not member:
        await ctx.send("❌ Kisi user ko mention karo. Example: `!whitelist @user`")
        return

    current = whitelist_db.get(member.id, set())
    lines = []
    for label, value, _ in WHITELIST_OPTIONS:
        tick = "✅" if value in current else "❌"
        lines.append(f"{tick} {label}")

    embed = discord.Embed(
        title=f"⚙️ Whitelist Settings — {member.display_name}",
        description=(
            f"**{member.mention}** ke liye permissions select karo.\n"
            f"Pehle se selected wo hain jo abhi ON hain.\n\n"
            + "\n".join(lines)
        ),
        color=discord.Color.blurple()
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text="60 seconds mein jawab do warna menu band ho jayega.")
    await ctx.send(embed=embed, view=WhitelistView(member))

@bot.command(aliases=['unwl'])
async def unwhitelist(ctx, member: discord.Member = None):
    if not is_owner(ctx):
        await ctx.send("❌ Sirf owner whitelist manage kar sakta hai.")
        return
    if not member:
        await ctx.send("❌ Kisi user ko mention karo. Example: `!unwhitelist @user`")
        return
    whitelist_db.pop(member.id, None)
    await ctx.send(f"✅ **{member.mention}** ki saari whitelist permissions hata di gayi.")

@bot.command(aliases=['wllist'])
async def whitelisted(ctx):
    if not is_owner(ctx):
        return
    if not whitelist_db:
        await ctx.send("📋 Koi user whitelist mein nahi hai.")
        return
    embed = discord.Embed(title="📋 Whitelist List", color=discord.Color.green())
    for uid, perms in whitelist_db.items():
        try:
            user = await bot.fetch_user(uid)
            name = str(user)
        except:
            name = f"User {uid}"
        perm_names = ", ".join(perms) if perms else "None"
        embed.add_field(name=name, value=f"`{perm_names}`", inline=False)
    await ctx.send(embed=embed)

# ═══════════════════════════════════════════════
#  START
# ═══════════════════════════════════════════════
keep_alive()
bot.run(os.environ['DISCORD_TOKEN'])
