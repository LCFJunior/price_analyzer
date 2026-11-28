import re
import time
import unicodedata

from playwright.sync_api import Locator, Page

from entities.product import Product
from services.product_factory import ProductFactory
from utils.money import Money


class MercadoLivreCollector:
    CARD_SELECTOR = "li.ui-search-layout__item"
    CARD_DATA_SCRIPT = """
        card => {
            const first = (...selectors) => {
                for (const selector of selectors) {
                    const element = card.querySelector(selector);
                    if (element) return element;
                }
                return null;
            };
            const text = element => {
                const value = element?.innerText?.trim();
                return value || null;
            };
            const title = first('.poly-component__title');
            const picture = first(
                '.poly-component__picture',
                "img[data-testid='picture']",
                'img'
            );
            const values = (...selectors) => {
                const result = [];
                for (const element of card.querySelectorAll(selectors.join(','))) {
                    result.push(element.getAttribute('aria-label') || '');
                    result.push(element.getAttribute('title') || '');
                }
                return result.filter(Boolean);
            };
            return {
                title: text(title),
                link: title?.getAttribute('href') || null,
                image_url: picture?.getAttribute('src')
                    || picture?.getAttribute('data-src') || null,
                current_price: text(first('.poly-price__amount')),
                old_price: text(first('.andes-money-amount--previous')),
                discount: text(first('.poly-price__discount-polylabel')),
                installments: text(first('.poly-price__installments')),
                seller: text(first('.poly-component__seller')),
                shipping: text(first('.poly-component__shipping-v2')),
                coupon_text: text(first(
                    '.poly-component__coupons .poly-coupons__pill'
                )),
                official_store: Boolean(first(
                    ".poly-component__seller svg[aria-label='Loja oficial']"
                )),
                full: Boolean(first("svg[aria-label='Enviado pelo FULL']")),
                card_text: card.innerText || '',
                accessibility_labels: values('[aria-label]', '[title]'),
            };
        }
    """

    INTERNATIONAL_TERMS = (
        "internacional",
        "compra internacional",
        "produto internacional",
        "envio internacional",
    )

    def __init__(
        self,
        page: Page,
    ):
        self.page = page

    def search(
        self,
        query: str,
    ) -> list[Product]:
        url = self._build_search_url(
            query
        )

        print(
            f"\nAbrindo:\n{url}\n"
        )

        self.page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=60_000,
        )

        self.page.wait_for_selector(
            self.CARD_SELECTOR,
            timeout=30_000,
        )

        cards = self.page.locator(self.CARD_SELECTOR)
        parsing_started = time.perf_counter()
        try:
            card_data = cards.evaluate_all(
                f"cards => cards.map(({self.CARD_DATA_SCRIPT}))"
            )
        except Exception as error:
            print(
                "Leitura rápida dos cards indisponível; "
                "usando extração individual: "
                f"{type(error).__name__}: {error}"
            )
            card_data = None

        total = len(card_data) if card_data is not None else cards.count()

        print(
            f"{total} produtos encontrados.\n"
        )

        products: list[Product] = []

        international_count = 0

        for index in range(total):
            try:
                product = (
                    self._product_from_card_data(card_data[index])
                    if card_data is not None
                    else self._parse_card(cards.nth(index))
                )

                if (
                    product.title
                    and product.link
                    and product.price is not None
                ):
                    products.append(
                        product
                    )

                    if product.international:
                        international_count += 1

            except Exception as error:
                print(
                    "Falha ao processar "
                    f"o card {index + 1}: "
                    f"{type(error).__name__}: "
                    f"{error}"
                )

        print(
            "Leitura e interpretação dos cards: "
            f"{time.perf_counter() - parsing_started:.2f}s "
            f"({total} card(s))\n"
        )

        if international_count > 0:
            print(
                "Anúncios internacionais "
                "identificados: "
                f"{international_count}\n"
            )

        coupon_offer_count = sum(
            product.coupon_offer_price is not None
            for product in products
        )
        print(
            "Preços com cupom exibidos nos cards: "
            f"{coupon_offer_count} "
            "(não confirmados)\n"
        )

        return products

    def _parse_card(
        self,
        card: Locator,
    ) -> Product:
        return self._product_from_card_data(
            card.evaluate(self.CARD_DATA_SCRIPT)
        )

    def _product_from_card_data(
        self,
        data: dict,
    ) -> Product:
        title = data.get("title")
        link = data.get("link")
        product_id = (
            self._extract_product_id(
                link
            )
        )

        product = ProductFactory.create(
            marketplace="Mercado Livre",
            title=title,
            price=data.get("current_price"),
            old_price=data.get("old_price"),
            discount=data.get("discount"),
            installments=data.get("installments"),
            seller=data.get("seller"),
            official_store=data.get("official_store", False),
            full=data.get("full", False),
            shipping=data.get("shipping"),
            link=link or "",
            image_url=data.get("image_url"),
            product_id=product_id,
        )

        # Não precisamos alterar ProductFactory agora.
        product.international = (
            self._is_international_data(data)
        )

        product.coupon_offer_price = (
            self._parse_coupon_offer_price(
                coupon_text=data.get("coupon_text"),
                listed_price=product.price,
            )
        )
        if product.coupon_offer_price is not None:
            product.coupon_valid = None
            product.coupon_source = (
                "mercado_livre_search_card"
            )

        return product

    def _is_international_data(self, data: dict) -> bool:
        text = " ".join((
            str(data.get("card_text") or ""),
            " ".join(data.get("accessibility_labels") or []),
        ))
        normalized_text = self._normalize_text(text)
        return any(
            self._normalize_text(term) in normalized_text
            for term in self.INTERNATIONAL_TERMS
        )

    @staticmethod
    def _parse_coupon_offer_price(
        *,
        coupon_text: str | None,
        listed_price: float | None,
    ) -> float | None:
        if (
            not coupon_text
            or listed_price is None
            or listed_price <= 0
        ):
            return None

        normalized_text = (
            MercadoLivreCollector._normalize_text(
                coupon_text
            )
        )
        if "cupom" not in normalized_text:
            return None

        if "r$" in normalized_text:
            offer_price = Money.parse(coupon_text)
        else:
            percentage_match = re.search(r"(\d+(?:[.,]\d+)?)\s*%", normalized_text)
            if percentage_match is None:
                return None
            percentage = float(percentage_match.group(1).replace(",", "."))
            if not 0 < percentage < 100:
                return None
            offer_price = listed_price * (1 - percentage / 100)
        if (
            offer_price is None
            or offer_price <= 0
            or offer_price >= listed_price
        ):
            return None

        return offer_price

    @staticmethod
    def _normalize_text(
        value: str | None,
    ) -> str:
        if not value:
            return ""

        normalized = (
            unicodedata.normalize(
                "NFKD",
                value.lower(),
            )
        )

        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(
                character
            )
        )

        normalized = re.sub(
            r"\s+",
            " ",
            normalized,
        )

        return normalized.strip()

    @staticmethod
    def _extract_product_id(
        link: str | None,
    ) -> str:
        if not link:
            return ""

        matches = re.findall(
            r"MLB\d+",
            link,
        )

        if not matches:
            return ""

        return matches[-1]

    @staticmethod
    def _build_search_url(
        query: str,
    ) -> str:
        normalized_query = (
            query.strip()
            .replace(
                " ",
                "-",
            )
        )

        return (
            "https://lista.mercadolivre.com.br/"
            f"{normalized_query}"
        )
