from analyzers.peer_price_analyzer import (
    PeerPriceStatistics,
)

from analyzers.price_analyzer import (
    PriceAnalyzer,
)

from database.repository import (
    PriceStatistics,
)

from entities.effective_price import (
    EffectivePrice,
)

from entities.product import (
    Product,
)


def create_product() -> Product:
    return Product(
        id="COUPON001",
        marketplace="Mercado Livre",
        title=(
            "Placa de Vídeo RTX 5070 "
            "12GB Produto Teste"
        ),
        price=3000.0,
        old_price=3500.0,
        discount=None,
        installments=None,
        seller="Loja Teste",
        official_store=True,
        full=True,
        shipping="Frete grátis",
        link=(
            "https://teste.com/"
            "COUPON001"
        ),
        image_url=None,
        international=False,
    )


def create_history() -> PriceStatistics:
    return PriceStatistics(
        observations=5,
        minimum_price=2850.0,
        maximum_price=3200.0,
        average_price=3020.0,
        median_price=3000.0,
        standard_deviation=110.0,
        previous_price=2950.0,
    )


def create_peers() -> PeerPriceStatistics:
    return PeerPriceStatistics(
        observations=4,
        minimum_price=2950.0,
        maximum_price=3250.0,
        average_price=3100.0,
        median_price=3100.0,
        comparison_scope=(
            "mesmo_tier_nacional"
        ),
        comparison_key=(
            "gpu_nvidia_rtx_5070_12gb"
        ),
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
        f"{opportunity.score}/100"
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

    for reason in (
        opportunity.reasons
    ):
        print(
            f"- {reason}"
        )


def main() -> None:
    product = create_product()

    history = create_history()

    peers = create_peers()

    analyzer = PriceAnalyzer(
        notification_threshold=70,
        minimum_history_observations=3,
    )

    # ==========================================================
    # SEM CUPOM
    # ==========================================================

    no_coupon = analyzer.analyze(
        product=product,
        statistics=history,
        peer_statistics=peers,
        effective_price=None,
    )

    print_opportunity(
        label="SEM CUPOM",
        opportunity=no_coupon,
    )

    # ==========================================================
    # CUPOM CONFIRMADO
    #
    # 3000 -> 2400
    # ==========================================================

    confirmed_coupon = (
        EffectivePrice(
            listed_price=3000.0,
            final_price=2400.0,
            coupon_discount=600.0,
            payment_discount=0.0,
            shipping_cost=0.0,
            coupon_code="RTX600",
            coupon_valid=True,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    with_coupon = analyzer.analyze(
        product=product,
        statistics=history,
        peer_statistics=peers,
        effective_price=(
            confirmed_coupon
        ),
    )

    print_opportunity(
        label="CUPOM CONFIRMADO",
        opportunity=with_coupon,
    )

    # ==========================================================
    # CUPOM NÃO CONFIRMADO
    # ==========================================================

    unconfirmed_coupon = (
        EffectivePrice(
            listed_price=3000.0,
            final_price=3000.0,
            coupon_discount=0.0,
            payment_discount=0.0,
            shipping_cost=0.0,
            coupon_code="RTX600",
            coupon_valid=None,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    with_unconfirmed_coupon = (
        analyzer.analyze(
            product=product,
            statistics=history,
            peer_statistics=peers,
            effective_price=(
                unconfirmed_coupon
            ),
        )
    )

    print_opportunity(
        label="CUPOM NÃO CONFIRMADO",
        opportunity=(
            with_unconfirmed_coupon
        ),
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

    # Sem cupom não deve parecer uma
    # super oportunidade.
    assert (
        no_coupon.should_notify
        is False
    )

    # Cupom confirmado deve melhorar
    # bastante o score.
    assert (
        with_coupon.score
        > no_coupon.score
    )

    assert (
        with_coupon.score
        >= 70
    )

    assert (
        with_coupon.should_notify
        is True
    )

    assert (
        with_coupon.opportunity_type
        in {
            "promocao",
            "queda_historica",
        }
    )

    # Deve usar o preço efetivo contra
    # histórico e peers.
    assert any(
        "mediana histórica"
        in reason
        for reason
        in with_coupon.reasons
    )

    assert any(
        "classe técnica"
        in reason
        for reason
        in with_coupon.reasons
    )

    assert any(
        "Cupom confirmado"
        in reason
        for reason
        in with_coupon.reasons
    )

    assert any(
        "RTX600"
        in reason
        for reason
        in with_coupon.reasons
    )

    assert any(
        "2400"
        in reason
        for reason
        in with_coupon.reasons
    )

    # Cupom não confirmado deve se
    # comportar como produto sem cupom.
    assert (
        with_unconfirmed_coupon.score
        == no_coupon.score
    )

    assert (
        with_unconfirmed_coupon
        .should_notify
        == no_coupon.should_notify
    )

    print(
        "✓ Produto sem cupom "
        "permaneceu normal"
    )

    print(
        "✓ Cupom confirmado reduziu "
        "o preço analisado"
    )

    print(
        "✓ Histórico utilizou "
        "o preço efetivo"
    )

    print(
        "✓ Peers utilizaram "
        "o preço efetivo"
    )

    print(
        "✓ Cupom confirmado gerou "
        "oportunidade real"
    )

    print(
        "✓ Cupom não confirmado "
        "não alterou a análise"
    )

    print(
        "\nTESTE CONCLUÍDO COM SUCESSO."
    )


if __name__ == "__main__":
    main()