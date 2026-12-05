// /templates: the public page around the template gallery (builder/TemplateGallery, shared with the dashboard's
// /me/templates). Every template, shown with the example person ("Sample resume") or with the signed-in person's own
// resume ("My details"). A card tap opens the large preview; "Use this template" applies it and opens the builder.
// Own details are drawn in this browser only, for the signed-in owner: nothing personal is in the page's HTML,
// its share image or any public cache.
import Header from '../components/Header';
import SiteFooter from '../components/SiteFooter';
import TemplateGallery, { KEYS } from './builder/TemplateGallery';

export default function Templates() {
  return (
    <>
      <Header />
      <main id="main" className="container stack g20" style={{ padding: '40px 16px 72px', maxWidth: 1320 }}>
        <div className="stack g8">
          <h1 className="display" style={{ fontSize: 'clamp(30px, 5vw, 44px)' }}>Resume templates</h1>
          <span className="muted">{KEYS.length} ATS-safe templates. Tap one to see it large — with the sample person or with your own details.</span>
        </div>
        <TemplateGallery />
      </main>
      <SiteFooter />
    </>
  );
}
