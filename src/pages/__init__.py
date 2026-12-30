from src.pages import (
    align,
    catalog,
    free_play,
    import_preview,
    practice,
    results,
    song_editor,
    trainer,
)

PAGES = {
    "catalog": catalog.open_page,
    "practice": practice.open_page,
    "results": results.open_page,
    "trainer": trainer.open_page,
    "drop": import_preview.open_page,
    "editor": song_editor.open_page,
    "align": align.open_page,
    "free": free_play.open_page,
}
