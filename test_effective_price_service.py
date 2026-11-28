from entities.product import Product
from services.pricing.effective_price_service import (
    EffectivePriceService,
)


def create_product(
    *,
    product_id: str,
    price: float | None,
) -> Product:
    return Product(
        id=product_id,
        marketplace="Mercado Livre",
        title="Produto de teste",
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


def print_result(
    *,
    label: str,
    result,
) -> None:
    print(
        "\n"
        + "=" * 80
    )

    print(
        label
    )

    print(
        "=" * 80
    )

    if result is None:
        print(
            "Resultado: None"
        )
        return

    print(
        f"Preço anunciado: "
        f"R$ {result.listed_price:.2f}"
    )

    print(
        f"Preço final: "
        f"R$ {result.final_price:.2f}"
    )

    print(
        f"Desconto cupom: "
        f"R$ {result.coupon_discount:.2f}"
    )

    print(
        f"Desconto pagamento: "
        f"R$ {result.payment_discount:.2f}"
    )

    print(
        f"Frete: "
        f"R$ {result.shipping_cost:.2f}"
    )

    print(
        f"Desconto total: "
        f"R$ {result.total_discount:.2f}"
    )

    print(
        f"Desconto total %: "
        f"{result.total_discount_percentage:.2f}%"
    )

    print(
        f"Cupom: "
        f"{result.coupon_code}"
    )

    print(
        f"Cupom válido: "
        f"{result.coupon_valid}"
    )

    print(
        f"Tem cupom: "
        f"{result.has_coupon}"
    )

    print(
        f"Cupom confirmado: "
        f"{result.has_confirmed_coupon}"
    )


def main() -> None:
    service = (
        EffectivePriceService()
    )

    # ==========================================================
    # SEM CUPOM
    # ==========================================================

    product_normal = create_product(
        product_id="NORMAL001",
        price=3000.0,
    )

    normal = service.calculate(
        product=product_normal,
    )

    print_result(
        label="SEM CUPOM",
        result=normal,
    )

    # ==========================================================
    # CUPOM CONFIRMADO
    # ==========================================================

    confirmed_coupon = (
        service.calculate(
            product=product_normal,
            coupon_discount=300.0,
            coupon_code="PROMO300",
            coupon_valid=True,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    print_result(
        label="CUPOM CONFIRMADO",
        result=confirmed_coupon,
    )

    # ==========================================================
    # CUPOM NÃO CONFIRMADO
    # ==========================================================

    unconfirmed_coupon = (
        service.calculate(
            product=product_normal,
            coupon_discount=300.0,
            coupon_code="PROMO300",
            coupon_valid=None,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    print_result(
        label="CUPOM NÃO CONFIRMADO",
        result=unconfirmed_coupon,
    )

    # ==========================================================
    # CUPOM INVÁLIDO
    # ==========================================================

    invalid_coupon = (
        service.calculate(
            product=product_normal,
            coupon_discount=300.0,
            coupon_code="PROMO300",
            coupon_valid=False,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    print_result(
        label="CUPOM INVÁLIDO",
        result=invalid_coupon,
    )

    # ==========================================================
    # CUPOM + PAGAMENTO
    # ==========================================================

    coupon_and_payment = (
        service.calculate(
            product=product_normal,
            coupon_discount=300.0,
            payment_discount=100.0,
            coupon_code="PROMO300",
            coupon_valid=True,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    print_result(
        label=(
            "CUPOM + DESCONTO "
            "DE PAGAMENTO"
        ),
        result=coupon_and_payment,
    )

    # ==========================================================
    # CUPOM + FRETE
    # ==========================================================

    coupon_and_shipping = (
        service.calculate(
            product=product_normal,
            coupon_discount=300.0,
            shipping_cost=50.0,
            coupon_code="PROMO300",
            coupon_valid=True,
            coupon_source=(
                "mercado_livre"
            ),
        )
    )

    print_result(
        label="CUPOM + FRETE",
        result=coupon_and_shipping,
    )

    # ==========================================================
    # DESCONTO MAIOR QUE O PREÇO
    # ==========================================================

    excessive_discount = (
        service.calculate(
            product=product_normal,
            coupon_discount=5000.0,
            coupon_valid=True,
            coupon_code="BUG5000",
        )
    )

    print_result(
        label=(
            "DESCONTO MAIOR "
            "QUE O PREÇO"
        ),
        result=excessive_discount,
    )

    # ==========================================================
    # PRODUTO SEM PREÇO
    # ==========================================================

    no_price_product = (
        create_product(
            product_id="NOPRICE001",
            price=None,
        )
    )

    no_price = service.calculate(
        product=no_price_product,
    )

    print_result(
        label="PRODUTO SEM PREÇO",
        result=no_price,
    )

    # ==========================================================
    # PRODUTO COM PREÇO ZERO
    # ==========================================================

    zero_price_product = (
        create_product(
            product_id="ZERO001",
            price=0.0,
        )
    )

    zero_price = service.calculate(
        product=zero_price_product,
    )

    print_result(
        label="PRODUTO COM PREÇO ZERO",
        result=zero_price,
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

    assert normal is not None

    assert (
        normal.listed_price
        == 3000.0
    )

    assert (
        normal.final_price
        == 3000.0
    )

    assert (
        normal.total_discount
        == 0.0
    )

    assert (
        normal.has_coupon
        is False
    )

    # ======================================================
    # CUPOM CONFIRMADO
    # ======================================================

    assert (
        confirmed_coupon
        is not None
    )

    assert (
        confirmed_coupon.final_price
        == 2700.0
    )

    assert (
        confirmed_coupon.coupon_discount
        == 300.0
    )

    assert (
        confirmed_coupon.total_discount
        == 300.0
    )

    assert (
        confirmed_coupon.total_discount_percentage
        == 10.0
    )

    assert (
        confirmed_coupon.has_coupon
        is True
    )

    assert (
        confirmed_coupon
        .has_confirmed_coupon
        is True
    )

    # ======================================================
    # CUPOM NÃO CONFIRMADO
    # ======================================================

    assert (
        unconfirmed_coupon
        is not None
    )

    assert (
        unconfirmed_coupon.final_price
        == 3000.0
    )

    assert (
        unconfirmed_coupon.coupon_discount
        == 0.0
    )

    assert (
        unconfirmed_coupon.coupon_valid
        is None
    )

    assert (
        unconfirmed_coupon.has_coupon
        is True
    )

    assert (
        unconfirmed_coupon
        .has_confirmed_coupon
        is False
    )

    # ======================================================
    # CUPOM INVÁLIDO
    # ======================================================

    assert (
        invalid_coupon
        is not None
    )

    assert (
        invalid_coupon.final_price
        == 3000.0
    )

    assert (
        invalid_coupon.coupon_discount
        == 0.0
    )

    assert (
        invalid_coupon.coupon_valid
        is False
    )

    # ======================================================
    # CUPOM + PAGAMENTO
    # ======================================================

    assert (
        coupon_and_payment
        is not None
    )

    assert (
        coupon_and_payment.final_price
        == 2600.0
    )

    assert (
        coupon_and_payment
        .payment_discount
        == 100.0
    )

    # ======================================================
    # CUPOM + FRETE
    # ======================================================

    assert (
        coupon_and_shipping
        is not None
    )

    assert (
        coupon_and_shipping.final_price
        == 2750.0
    )

    # ======================================================
    # EXCESSO
    # ======================================================

    assert (
        excessive_discount
        is not None
    )

    assert (
        excessive_discount.final_price
        == 0.0
    )

    # ======================================================
    # PRODUTO INVÁLIDO
    # ======================================================

    assert no_price is None

    assert zero_price is None

    print(
        "✓ Preço sem cupom preservado"
    )

    print(
        "✓ Cupom confirmado aplicado"
    )

    print(
        "✓ Cupom não confirmado "
        "não altera preço"
    )

    print(
        "✓ Cupom inválido "
        "não altera preço"
    )

    print(
        "✓ Desconto de pagamento aplicado"
    )

    print(
        "✓ Frete incorporado "
        "ao preço efetivo"
    )

    print(
        "✓ Desconto excessivo "
        "não gera preço negativo"
    )

    print(
        "✓ Produto sem preço rejeitado"
    )

    print(
        "✓ Produto com preço zero rejeitado"
    )

    print(
        "\nTESTE CONCLUÍDO COM SUCESSO."
    )


if __name__ == "__main__":
    main()