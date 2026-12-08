import discord


def is_staff(member: discord.Member, settings: dict | None = None) -> bool:
    p = member.guild_permissions
    if p.administrator or p.manage_guild or p.manage_messages or p.moderate_members:
        return True
    if settings:
        staff = set(settings.get("tickets", {}).get("staff_roles") or [])
        if staff & {r.id for r in member.roles}:
            return True
    return False


def hierarchy_error(actor: discord.Member, target: discord.Member) -> str | None:
    guild = actor.guild
    if target.id == guild.owner_id:
        return "You can't punish the server owner."
    if target.id == actor.id:
        return "You can't do that to yourself."
    if target.id == guild.me.id:
        return "I can't punish myself."
    if actor.id != guild.owner_id and target.top_role >= actor.top_role:
        return "This member has a role equal to or higher than yours."
    if target.top_role >= guild.me.top_role:
        return "My role is not above this member's role: move my role higher in the role list."
    return None
