import i18n


def test_traduccion_y_markup():
    i18n.configurar("English (EN)", "USD ($)")
    assert i18n.traducir("[b]Total gastado[/b]") == "[b]Total spent[/b]"
    assert i18n.traducir("Mostrando 1 - 10 de 62 movimientos") == "Showing 1 - 10 of 62 transactions"
    assert i18n.traducir("Alimentación") == "Food"
    assert i18n.traducir("Texto sin traducción") == "Texto sin traducción"


def test_conversion_de_moneda():
    i18n.configurar("Español (ES)", "EUR (€)")
    assert i18n.traducir("$ 100.00") == "€ 92.00"
    assert i18n.traducir("MONTO ($)") == "MONTO (€)"
    assert abs(i18n.a_base(i18n.a_moneda(250)) - 250) < 1e-9
    i18n.configurar("Español (ES)", "MXN (Peso)")
    assert i18n.traducir("Menos de MX$100") == "Menos de MX$100"  # no se convierte dos veces
    i18n.configurar("es", "USD")
    assert i18n.traducir("$ 5.00") == "$ 5.00"
