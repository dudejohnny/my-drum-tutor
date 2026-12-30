from src.pages import (
    align,
    catalog,
    free_play,
    history,
    import_preview,
    practice,
    results,
    settings,
    song_editor,
    statistics,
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
    "history": history.open_page,
    "statistics": statistics.open_page,
    "settings": settings.open_page,
}
