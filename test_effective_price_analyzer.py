from analyzers.price_analyzer import (
    PriceAnalyzer,
)

from entities.effective_price import (
    EffectivePrice,
)

from entities.product import (
    Product,
)


def create_product(
    *,
    product_id: str,
    price: float,
) -> Product:
    return Product(
        id=product_id,
        marketplace="Mercado Livre",
        title="Produto Teste",
        price=price,
        old_price=None,
        discount=None,
        installments=None,
        seller="Loja Teste",
        official_store=False,
        full=False,
        shipping=None,
        link=f"https://teste.com/{product_id}",
        image_url=None,
        international=False,
    )


def print_opportunity(
    *,
    label: str,
    opportunity,
) -> None:
    print(
        "\n"
        + "=" * 80
    )

    print(label)

    print(
        "=" * 80
    )

    print(
        f"Score: "
        f"{opportunity.score}"
    )

    print(
        f"Tipo: "
        f"{opportunity.opportunity_type}"
    )

    print(
        f"Confiança: "
        f"{opportunity.confidence}"
    )

    print(
        f"Notificar: "
        f"{opportunity.should_notify}"
    )

    print(
        "Motivos:"
    )

    if not opportunity.reasons:
        print(
            "- Nenhum"
        )

        return

    for reason in opportunity.reasons:
        print(
            f"- {reason}"
        )


def main() -> None:
    analyzer = PriceAnalyzer(
        notification_threshold=70,
        minimum_history_observations=3,
    )

    product = create_product(
        product_id="TEST001",
        price=3000.0,
    )

    # ==========================================================
    # 1. SEM CUPOM
    #
    # Sem histórico e sem peers.
    # Não deve gerar promoção.
    # ==========================================================

    no_coupon = analyzer.analyze(
        product=product,
        statistics=None,
        peer_statistics=None,
        effective_price=None,
    )

    print_opportunity(
        label="SEM CUPOM",
        opportunity=no_coupon,
    )

    # ==========================================================
    # 2. CUPOM CONFIRMADO
    #
    # R$ 3.000 -> R$ 2.400
    #
    # Como ainda não temos histórico nem peers,
    # o cupom sozinho não deve criar uma promoção
    # de alta confiança.
    #
    # Ele apenas adiciona o sinal comercial.
    # ==========================================================

    confirmed_effective_price = (
        EffectivePrice(
            listed_price=3000.0,
            final_price=2400.0,
            coupon_discount=600.0,
            payment_discount=0.0,
            shipping_cost=0.0,
            coupon_code="PROMO600",
            coupon_valid=True,
            coupon_source="mercado_livre",
        )
    )

    confirmed_coupon = analyzer.analyze(
        product=product,
        statistics=None,
        peer_statistics=None,
        effective_price=(
            confirmed_effective_price
        ),
    )

    print_opportunity(
        label="CUPOM CONFIRMADO",
        opportunity=confirmed_coupon,
    )

    # ==========================================================
    # 3. CUPOM NÃO CONFIRMADO
    #
    # Mesmo que exista um código, o preço efetivo
    # continua sendo R$ 3.000.
    # ==========================================================

    unconfirmed_effective_price = (
        EffectivePrice(
            listed_price=3000.0,
            final_price=3000.0,
            coupon_discount=0.0,
            payment_discount=0.0,
            shipping_cost=0.0,
            coupon_code="PROMO600",
            coupon_valid=None,
            coupon_source="mercado_livre",
        )
    )

    unconfirmed_coupon = analyzer.analyze(
        product=product,
        statistics=None,
        peer_statistics=None,
        effective_price=(
            unconfirmed_effective_price
        ),
    )

    print_opportunity(
        label="CUPOM NÃO CONFIRMADO",
        opportunity=unconfirmed_coupon,
    )

    # ==========================================================
    # 4. CUPOM INVÁLIDO
    # ==========================================================

    invalid_effective_price = (
        EffectivePrice(
            listed_price=3000.0,
            final_price=3000.0,
            coupon_discount=0.0,
            payment_discount=0.0,
            shipping_cost=0.0,
            coupon_code="PROMO600",
            coupon_valid=False,
            coupon_source="mercado_livre",
        )
    )

    invalid_coupon = analyzer.analyze(
        product=product,
        statistics=None,
        peer_statistics=None,
        effective_price=(
            invalid_effective_price
        ),
    )

    print_opportunity(
        label="CUPOM INVÁLIDO",
        opportunity=invalid_coupon,
    )

    # ==========================================================
    # VERIFICAÇÕES AUTOMÁTICAS
    # ==========================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "VERIFICAÇÕES AUTOMÁTICAS"
    )

    print(
        "=" * 80
    )

    # ----------------------------------------------------------
    # Sem cupom
    # ----------------------------------------------------------

    assert (
        no_coupon.score
        == 0
    )

    assert (
        no_coupon.should_notify
        is False
    )

    assert (
        no_coupon.opportunity_type
        == "normal"
    )

    print(
        "✓ Produto normal sem cupom "
        "não gera oportunidade"
    )

    # ----------------------------------------------------------
    # Cupom confirmado
    # ----------------------------------------------------------

    assert (
        confirmed_coupon.score
        > no_coupon.score
    )

    assert any(
        "Cupom confirmado"
        in reason
        for reason
        in confirmed_coupon.reasons
    )

    assert any(
        "PROMO600"
        in reason
        for reason
        in confirmed_coupon.reasons
    )

    assert any(
        "2400"
        in reason
        for reason
        in confirmed_coupon.reasons
    )

    print(
        "✓ Cupom confirmado influencia "
        "a análise"
    )

    print(
        "✓ Código do cupom aparece "
        "nos motivos"
    )

    print(
        "✓ Preço efetivo aparece "
        "nos motivos"
    )

    # ----------------------------------------------------------
    # Cupom não confirmado
    # ----------------------------------------------------------

    assert (
        unconfirmed_coupon.score
        == no_coupon.score
    )

    assert not any(
        "Cupom confirmado"
        in reason
        for reason
        in unconfirmed_coupon.reasons
    )

    print(
        "✓ Cupom não confirmado "
        "não aumenta score"
    )

    # ----------------------------------------------------------
    # Cupom inválido
    # ----------------------------------------------------------

    assert (
        invalid_coupon.score
        == no_coupon.score
    )

    assert not any(
        "Cupom confirmado"
        in reason
        for reason
        in invalid_coupon.reasons
    )

    print(
        "✓ Cupom inválido "
        "não aumenta score"
    )

    print(
        "\nTESTE CONCLUÍDO COM SUCESSO."
    )


if __name__ == "__main__":
    main()