from django import template
from portal.rich_text import display_rich

register = template.Library()
register.filter("municipal_rich", display_rich)
