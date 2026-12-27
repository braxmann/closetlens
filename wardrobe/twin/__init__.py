"""The digital twin: body measurements estimated from height and weight, and a 3D body that has them.

Python only prepares the model file once (scripts/app/build_twin.py). The calculation for one person runs in the browser
(web/static/twin/body.js), so it reacts at once and nobody's data has to leave the device.
"""
