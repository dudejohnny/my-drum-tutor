from src.__main__ import main


def test_main_prints_app_name(capsys):
    main()
    assert capsys.readouterr().out == "my-drum-tutor\n"
