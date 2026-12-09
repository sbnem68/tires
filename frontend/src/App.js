import "@/App.css";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { SiteProvider } from "@/context/SiteContext";
import { captureAttribution } from "@/lib/attribution";
import AdminAccountsPage from "@/pages/AdminAccountsPage";
import AdminLeadsPage from "@/pages/AdminLeadsPage";
import AdminDeskPage from "@/pages/AdminDeskPage";
import AdminOffersPage from "@/pages/AdminOffersPage";
import AdminProspectsPage from "@/pages/AdminProspectsPage";
import AdminShopsPage from "@/pages/AdminShopsPage";
import ArchitectureReviewPage from "@/pages/ArchitectureReviewPage";
import CityPage from "@/pages/CityPage";
import HomePage from "@/pages/HomePage";
import NotFoundPage from "@/pages/NotFoundPage";
import QuotePage from "@/pages/QuotePage";
import ShopPage from "@/pages/ShopPage";
import ShopReplyPage from "@/pages/ShopReplyPage";
import TireMatchPage from "@/pages/TireMatchPage";

// Capture the landing URL, referrer and campaign parameters once, before any routing or redirect.
captureAttribution();

function App() {
  return (
    <BrowserRouter>
      <SiteProvider>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/tire-match" element={<TireMatchPage />} />
          {/* Staging-only internal page; its API returns 404 in production. */}
          <Route path="/internal/architecture" element={<ArchitectureReviewPage />} />
          <Route path="/admin/desk" element={<AdminDeskPage />} />
          <Route path="/admin/offers" element={<AdminOffersPage />} />
          <Route path="/admin/leads" element={<AdminLeadsPage />} />
          <Route path="/admin/prospects" element={<AdminProspectsPage />} />
          <Route path="/admin/shops" element={<AdminShopsPage />} />
          <Route path="/admin/accounts" element={<AdminAccountsPage />} />
          {/* The driver's quote link. Declared before /:citySlug or the city page would claim "q". */}
          <Route path="/q/:token" element={<QuotePage />} />
          {/* The shop's own private link, same idea and same place in the route order. */}
          <Route path="/shop/:token" element={<ShopPage />} />
          {/* The shop's reply to an ask, opened from the email. Same credential model, same place. */}
          <Route path="/r/:token" element={<ShopReplyPage />} />
          <Route path="/:citySlug" element={<CityPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </SiteProvider>
    </BrowserRouter>
  );
}

export default App;
