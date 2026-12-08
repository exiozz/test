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
        return "Impossible de sanctionner le propriétaire du serveur."
    if target.id == actor.id:
        return "Tu ne peux pas faire ça sur toi-même."
    if target.id == guild.me.id:
        return "Je ne peux pas me sanctionner moi-même."
    if actor.id != guild.owner_id and target.top_role >= actor.top_role:
        return "Ce membre a un rôle égal ou supérieur au tien."
    if target.top_role >= guild.me.top_role:
        return "Mon rôle est inférieur ou égal à celui de ce membre : monte mon rôle dans la liste."
    return None
