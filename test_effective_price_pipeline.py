import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from analyzers.bug_engine import BugEngine
from analyzers.opportunity_engine import OpportunityEngine
from analyzers.peer_price_analyzer import PeerPriceStatistics
from analyzers.promotion_engine import PromotionEngine
from database.repository import PriceStatistics
from database.database import Database
from database.notification_repository import NotificationRepository
from database.repository import ProductRepository
from entities.effective_price import EffectivePrice
from entities.opportunity import Opportunity
from entities.product import Product
from entities.product_profile import ProductProfile
from notifications.telegram import TelegramNotifier
from marketplaces.mercadolivre.collector import MercadoLivreCollector
from services.pricing.effective_price_service import EffectivePriceService


def make_product() -> Product:
    return Product(
        id="MLB-COUPON-1",
        marketplace="Mercado Livre",
        title="Placa RTX 5070",
        price=3000.0,
        old_price=3500.0,
        discount=None,
        installments=None,
        seller="Loja teste",
        official_store=True,
        full=True,
        shipping="Frete grátis",
        link="https://example.test/product",
        image_url=None,
    )


def make_engine() -> OpportunityEngine:
    return OpportunityEngine(
        bug_engine=BugEngine(),
        promotion_engine=PromotionEngine(
            notification_threshold=70,
            minimum_history_observations=3,
        ),
    )


def make_profile() -> ProductProfile:
    return ProductProfile(
        product_id="MLB-COUPON-1",
        brand="NVIDIA",
        model="RTX 5070",
        memory_gb=12,
        variant=None,
        broad_key="gpu_nvidia",
        tier_key="gpu_rtx_5070",
        strict_key="gpu_rtx_5070_12gb",
        attributes={"identity_confidence": "alta"},
    )


def make_history() -> PriceStatistics:
    return PriceStatistics(
        observations=5,
        minimum_price=2850.0,
        maximum_price=3200.0,
        average_price=3020.0,
        median_price=3200.0,
        standard_deviation=110.0,
        previous_price=2950.0,
    )


def make_peers() -> PeerPriceStatistics:
    return PeerPriceStatistics(
        observations=4,
        minimum_price=2950.0,
        maximum_price=3250.0,
        average_price=3300.0,
        median_price=3300.0,
        comparison_scope="mesmo_tier_nacional",
        comparison_key="gpu_rtx_5070",
    )


def analyze(effective_price: EffectivePrice | None):
    return make_engine().analyze(
        product=make_product(),
        profile=make_profile(),
        statistics=make_history(),
        peer_statistics=make_peers(),
        effective_price=effective_price,
    )


def test_confirmed_coupon_changes_promotion_analysis_price():
    without_coupon = analyze(None)
    with_coupon = analyze(
        EffectivePrice(
            listed_price=3000.0,
            final_price=2400.0,
            coupon_discount=600.0,
            coupon_code="RTX600",
            coupon_valid=True,
            coupon_source="mercado_livre",
        )
    )

    assert with_coupon.score > without_coupon.score
    assert with_coupon.should_notify
    assert with_coupon.effective_price.final_price == 2400.0
    assert with_coupon.product.price == 3000.0
    assert any("RTX600" in reason for reason in with_coupon.reasons)
    assert any("Preço bem abaixo do histórico" in reason for reason in with_coupon.reasons)
    assert any("mesma classe técnica" in reason for reason in with_coupon.reasons)


def test_unconfirmed_coupon_offer_is_conditional_signal_only():
    without_coupon = analyze(None)
    unconfirmed = analyze(
        EffectivePrice(
            listed_price=3000.0,
            final_price=3000.0,
            coupon_code="RTX600",
            coupon_valid=None,
            coupon_source="mercado_livre",
            coupon_offer_price=2400.0,
        )
    )

    assert unconfirmed.score > without_coupon.score
    assert unconfirmed.should_notify
    assert not without_coupon.should_notify
    assert unconfirmed.effective_price.final_price == 3000.0
    assert unconfirmed.confidence == "media"
    assert any("elegibilidade ainda não confirmada" in reason for reason in unconfirmed.reasons)


def test_telegram_message_shows_confirmed_effective_price_and_coupon():
    opportunity = analyze(
        EffectivePrice(
            listed_price=3000.0,
            final_price=2400.0,
            coupon_discount=600.0,
            coupon_code="RTX600",
            coupon_valid=True,
        )
    )

    message = TelegramNotifier.format_opportunity(opportunity)

    assert "R$ 2.400,00" in message
    assert "Cupom aplicado" in message
    assert "RTX600" in message
class EffectivePricePipelineTests(unittest.TestCase):
    def test_coupon_confirmed_reaches_promotion_analysis(self):
        test_confirmed_coupon_changes_promotion_analysis_price()

    def test_unconfirmed_coupon_is_conditional_signal_not_applied(self):
        test_unconfirmed_coupon_offer_is_conditional_signal_only()

    def test_telegram_shows_confirmed_coupon_price(self):
        test_telegram_message_shows_confirmed_effective_price_and_coupon()

    def test_repository_baseline_uses_effective_price_when_present(self):
        with TemporaryDirectory() as directory:
            database = Database(
                str(Path(directory) / "prices.sqlite")
            )
            repository = ProductRepository(database)
            product = make_product()

            repository.save_products(
                [product],
                effective_prices={product.id: 2400.0},
            )

            baseline = repository.get_baseline_statistics(
                product_id=product.id,
                marketplace=product.marketplace,
            )

            self.assertEqual(baseline.minimum_price, 2400.0)
            self.assertEqual(baseline.maximum_price, 2400.0)

            repository.save_products([product])
            baseline = repository.get_baseline_statistics(
                product_id=product.id,
                marketplace=product.marketplace,
            )

            self.assertEqual(baseline.observations, 2)
            self.assertEqual(baseline.median_price, 2700.0)

    def test_existing_database_gets_effective_price_column(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.sqlite"
            with sqlite3.connect(path) as connection:
                connection.execute(
                    """
                    CREATE TABLE price_history (
                        history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_id TEXT NOT NULL,
                        marketplace TEXT NOT NULL,
                        price REAL NOT NULL,
                        old_price REAL,
                        discount TEXT,
                        installments TEXT,
                        shipping TEXT,
                        collected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            connection.close()

            Database(str(path))
            with sqlite3.connect(path) as connection:
                columns = {
                    row[1]
                    for row in connection.execute(
                        "PRAGMA table_info(price_history)"
                    )
                }
            connection.close()

            self.assertTrue(
                {
                    "effective_price",
                    "coupon_offer_price",
                    "coupon_offer_discount",
                    "coupon_discount",
                    "coupon_code",
                    "coupon_valid",
                    "coupon_source",
                }.issubset(columns)
            )

    def test_repository_persists_unconfirmed_coupon_observation(self):
        with TemporaryDirectory() as directory:
            database = Database(
                str(Path(directory) / "coupon_history.sqlite")
            )
            repository = ProductRepository(database)
            product = make_product()
            product.price = 5000.0
            product.coupon_offer_price = 4408.68
            product.coupon_valid = None
            product.coupon_source = "mercado_livre_search_card"

            repository.save_products(
                [product],
                effective_prices={product.id: 5000.0},
            )

            with database.connect() as connection:
                row = connection.execute(
                    """
                    SELECT
                        effective_price,
                        coupon_offer_price,
                        coupon_offer_discount,
                        coupon_discount,
                        coupon_valid,
                        coupon_source
                    FROM price_history
                    WHERE product_id = ?
                    """,
                    (product.id,),
                ).fetchone()

            self.assertEqual(row["effective_price"], 5000.0)
            self.assertAlmostEqual(row["coupon_offer_price"], 4408.68)
            self.assertAlmostEqual(row["coupon_offer_discount"], 591.32)
            self.assertEqual(row["coupon_discount"], 0.0)
            self.assertIsNone(row["coupon_valid"])
            self.assertEqual(
                row["coupon_source"],
                "mercado_livre_search_card",
            )

    def test_notification_history_records_effective_price(self):
        with TemporaryDirectory() as directory:
            database = Database(
                str(Path(directory) / "notifications.sqlite")
            )
            product = make_product()
            ProductRepository(database).save_products([product])
            repository = NotificationRepository(database)
            effective_price = EffectivePrice(
                listed_price=3000.0,
                final_price=2400.0,
                coupon_discount=600.0,
                coupon_code="RTX600",
                coupon_valid=True,
            )
            opportunity = Opportunity(
                product=product,
                score=80,
                should_notify=True,
                reasons=["Cupom confirmado aplicado"],
                opportunity_type="promocao",
                confidence="alta",
                effective_price=effective_price,
            )

            repository.save_notification(opportunity)
            last_notification = repository.get_last_notification(
                product_id=product.id,
                marketplace=product.marketplace,
            )

            self.assertEqual(last_notification.price, 2400.0)

    def test_collector_parses_coupon_price_but_marks_it_unconfirmed(self):
        offer_price = MercadoLivreCollector._parse_coupon_offer_price(
            coupon_text="R$ 4.408,68 com Cupom",
            listed_price=5000.0,
        )

        self.assertEqual(offer_price, 4408.68)
        self.assertEqual(
            MercadoLivreCollector._parse_coupon_offer_price(
                coupon_text="10% de desconto com cupom",
                listed_price=5000.0,
            ),
            4500.0,
        )

        product = make_product()
        product.price = 5000.0
        product.coupon_offer_price = offer_price
        product.coupon_source = "mercado_livre_search_card"
        effective_price = EffectivePriceService().calculate(
            product=product,
            coupon_discount=product.coupon_discount,
            coupon_valid=product.coupon_valid,
            coupon_source=product.coupon_source,
            coupon_offer_price=product.coupon_offer_price,
        )

        self.assertEqual(effective_price.final_price, 5000.0)
        self.assertEqual(effective_price.coupon_discount, 0.0)
        self.assertAlmostEqual(
            effective_price.coupon_offer_discount,
            591.32,
        )
        self.assertFalse(effective_price.has_confirmed_coupon)

        opportunity = make_engine().analyze(
            product=product,
            profile=make_profile(),
            statistics=make_history(),
            peer_statistics=make_peers(),
            effective_price=effective_price,
        )
        message = TelegramNotifier.format_opportunity(opportunity)
        self.assertIn("R$ 5.000,00", message)
        self.assertIn("R$ 4.408,68", message)
        self.assertIn("não confirmado", message)

class CouponMonitorIntegrationTests(unittest.TestCase):
    def test_monitor_persists_unconfirmed_coupon_without_applying_it(self):
        from analyzers.peer_price_analyzer import PeerPriceAnalyzer
        from analyzers.product_filter import ProductFilter
        from entities.candidate_validation import CandidateValidationResult
        from entities.search_rule import SearchRule
        from services.candidate_selector import CandidateSelector
        from services.listing_validator import ListingValidator
        from services.monitor_service import MonitorService
        from services.product_classifier import ProductClassifier

        product = make_product()
        product.title = "Placa de Vídeo ASUS Prime RTX 5070 12GB"
        product.price = 5000.0
        product.coupon_offer_price = 4408.68
        product.coupon_valid = None
        product.coupon_source = "mercado_livre_search_card"

        class FakeCollector:
            def search(self, query):
                return [product]

        class FakeCandidateValidator:
            def validate(self, candidate):
                return CandidateValidationResult(
                    status="valid",
                    reasons=("Validação simulada.",),
                )

        class FakeNotifier:
            def send_opportunity(self, opportunity):
                raise AssertionError("Este cenário não deve enviar notificações")

        with TemporaryDirectory() as directory:
            database = Database(str(Path(directory) / "coupon-monitor.sqlite"))
            service = MonitorService(
                collector=FakeCollector(),
                product_filter=ProductFilter(),
                listing_validator=ListingValidator(),
                candidate_validator=FakeCandidateValidator(),
                classifier=ProductClassifier(),
                candidate_selector=CandidateSelector(),
                peer_analyzer=PeerPriceAnalyzer(
                    minimum_strict_peers=2,
                    minimum_broad_peers=4,
                ),
                opportunity_engine=make_engine(),
                product_repository=ProductRepository(database),
                notification_repository=NotificationRepository(database),
                notifier=FakeNotifier(),
            )

            result = service.run(
                search_query="RTX 5070",
                relevance_rule=SearchRule(required_terms=("rtx", "5070")),
                notifications_enabled=False,
            )

            self.assertEqual(result.collected_count, 1)
            self.assertEqual(result.saved_observations, 1)
            self.assertEqual(len(result.analyzed_products), 1)
            analyzed = result.analyzed_products[0]
            self.assertEqual(analyzed.opportunity.product.price, 5000.0)
            self.assertEqual(analyzed.opportunity.effective_price.final_price, 5000.0)
            self.assertIsNone(analyzed.opportunity.effective_price.coupon_valid)

            with database.connect() as connection:
                row = connection.execute(
                    """
                    SELECT price, effective_price, coupon_offer_price,
                           coupon_offer_discount, coupon_discount,
                           coupon_valid, coupon_source
                    FROM price_history
                    WHERE product_id = ?
                    """,
                    (product.id,),
                ).fetchone()

            self.assertEqual(row["price"], 5000.0)
            self.assertEqual(row["effective_price"], 5000.0)
            self.assertAlmostEqual(row["coupon_offer_price"], 4408.68)
            self.assertAlmostEqual(row["coupon_offer_discount"], 591.32)
            self.assertEqual(row["coupon_discount"], 0.0)
            self.assertIsNone(row["coupon_valid"])
            self.assertEqual(row["coupon_source"], "mercado_livre_search_card")
