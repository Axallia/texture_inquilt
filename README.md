## What Axalla's Texture Inquilt is?
Texture Inquilt is a ~~fairly powerful~~ *frekin jank* tool (the legacy version (AKA this one), I am working on a rewrite cus it hurts me to look at this current code and how it handles things), allowing the both slicing atlases into individual textures, and stitching other textures into single atlases, using cut and sew pattern configs, some primitive macros, and a console interface.
You could combine all textures you want into a single atlas, modify them all at once, and then slice them all back.<br>
_Also while it was initially designed with minecraft in mind, it really doesn't have anything minecraft-specific in it, so it's just a general texture stitching&slicing tool._


## How to use it
The full docs with a TON examples should be viewed on the [wiki_page]()<br>
It's quite detailed and lengthy, but you should give it a read before trying out the actual thing, or better yet, try the examples yourself!

# ⚠ DEPENDENCIES!!!
**It won't run right out of the box, as you need to install `pillow` module for Python (and obviously Python itself (NOT 3.14 or later, it doesn't work on it, it was tested and written on 3.13.0 so this is the recommended Python version))**<br>
Make sure you have both (download python on the [offical site](https://www.python.org/downloads/release/python-3130/)), and have `pillow`//(insert a link to it) installed using a `pip install pillow` command in the terminal/cmd/console/however you wish to call it.
