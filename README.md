This is a prototype of a predictive astronomical state system, and eventually, an interpretive model for any given state produced.

The name

"Orae Aevara"

is a playful iteration of latin morphology that I made up shortened from a latin phrase that I also made up

Orare aevum vera "Pray for the age of truth"

or something like that (I'm not a linguist - or a programmer actually).



The scientific engine, written in Python inside of COSMOLOGY, computes a whole host of astronomical variables based on any time given as t. The "Observatory" in frontend uses this engine to compute the current cosmological state using only the host device's local time as its input. It works completely offline. It is also validated using data from various observatories over time to account for error. It is generally accurate for most variables like planetary position and motion for a very long time. It also includes different frames, heliocentric, geocentric, and baryocentric.



The major zones for improvement are in two areas

(1) the all around technical debt of the system for using Python for the scientific engine, then downstream -> the runtime, and packaging.

(2) calculations proven innaccurate, which are few. Mainly this is illumination of the moon. The lunar phases are typically off by about + or - a day at most because ..I don't know. Maybe using the longitudinal angle from the wrong frame (Baryocentric vs Heliocentric?). The other innaccuracy is in the solar and lunar eclipse paths. I simply did not put enough attention to it. But I do plan to come back to these later.



There is also the "Calendar" in frontend, or CALENDAR in backend, that together uses the Cosmological engine to design a graph of real time cycles and then indexes them into a structured calendar.

The calendar is based on the tropical zodiac, meaning that its year begins at the vernal equinox and that every month is partitioned as 30 degrees worth of the sun's transit through the ecliptic. And then labeled per zodiac (despite that the precession of the equinox technically shifts the ecliptic off from the background constellations they are labeled after - such is the tropical zodiac system which is more seasonally aligned anyway). Future iterations will include a sidereal calendar and a dedicated lunar calendar. The weeks are organized in clusters of days closest to each phase change (slightly innaccurate though). The "midnight" or day to day boundary is 11:11am since the calendar begins at the winter solstice of what I call the mayan epoch, 11:11am of 12-21-2012 (yes actually - the winter solstice was at 11:11am when the world ended!) Kind of overlooked the whole "midnight" part though during indexing.



The installer building and signing barely works. I managed to create an .exe file and in theory the desktop installers for Linux and Mac should build properly (I haven't tested it). The mobile apps don't quite work yet because of runtime issues (downstream technical debt for using Python instead of Rust for the scientific engine). I plan to rewrite the whole engine in rust instead and then at that point will fix all other issues.



This is only a protope, and a project I created for the sake of my own satisfaction. I still wanted to share it anyway.
