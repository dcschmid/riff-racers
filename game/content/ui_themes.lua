-- Decorative presentation only. World IDs come from the existing content catalog.
-- Omitted values inherit the genre-neutral Core palette; no layout, input or status roles here.
return {
    themes={
        default={motif="waveform",ambience=1},
        metal={accent={1,.22,.045},secondary={1,.48,.08},background={.105,.115,.215},
            motif="stage",ambience=.75,track_accents=true,
            ui_cues={navigate={pitch=.98,gain=.85},confirm={pitch=1.02},back={pitch=.98},disabled={gain=.9}}},
    },
    worlds={metal="metal"},
}
