"""Captured Persona editor evidence; not current server limits or import guarantee."""
PERSONA_CAPS={'name':120, **dict.fromkeys(('appearance','personality','background','likes','dislikes'),6000),'details':10000}
PERSONA_PRONOUNS=('','she/her','he/him','they/them','she/they','he/they','any pronouns')
PERSONA_LABELS={'name':'Name','pronouns':'Pronouns','appearance':'Appearance','personality':'Personality','background':'Background','likes':'Likes','dislikes':'Dislikes','details':'Anything else','image_url':'Photo'}
PERSONA_SETTINGS={'use_in_chats':'Use in chats','character_refs':'Assign to characters','lorebook_refs':'Attached lorebooks (manual association)'}
