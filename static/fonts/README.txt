Fonts
=====
The design uses three families, loaded from Google Fonts in base.html / base_admin.html:

  - Space Grotesk  (headings)
  - Inter          (body)
  - JetBrains Mono (code, labels)

Every font stack has a system fallback, so the site renders correctly offline.

To self-host (optional, recommended for production):
  1. Download the .woff2 files for the weights listed in the <link> tag.
  2. Place them in this folder.
  3. Add @font-face rules to static/css/theme.css that point to
     "{% static 'fonts/<file>.woff2' %}" equivalents (use url("../fonts/<file>.woff2") in CSS).
  4. Remove the Google Fonts <link>/<preconnect> tags from the base templates.
