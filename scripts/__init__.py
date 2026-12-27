"""Command line programs. Start them from the project root, for example: python -m scripts.recognition.evaluate --help

dataset/      build the training dataset, freeze the test and validation sets
recognition/  measure, train and shrink the attribute recognition (M4 to M7)
app/          prepare files for the app and the browser extension
body3d/       patterns, draping, body models and avatar frames (M10 to M16)

Code that several programs need lives in wardrobe/. Scripts never import from each other.
"""
