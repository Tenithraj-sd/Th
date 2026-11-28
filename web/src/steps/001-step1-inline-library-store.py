# 1 ── inline LibraryStore before the main script (single-file app: nothing extra to copy to www/)
rep("<script>\n(() => {\n  'use strict';\n",
    "<script id=\"aura-library-store\">\n" + store_js.rstrip('\n') + "\n</script>\n\n<script>\n(() => {\n  'use strict';\n")
