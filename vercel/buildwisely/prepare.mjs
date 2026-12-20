import { readFileSync, writeFileSync } from "node:fs";

// A deployment without its database can show the portals but must not take credentials.
if (!process.env.DATABASE_URL || !process.env.DJANGO_SECRET_KEY) {
  for (const role of ["client", "architect", "manager", "admin"]) {
    const file = `public/${role}/index.html`;
    const html = readFileSync(file, "utf8");
    const notice = `<div role="status" style="padding:14px 18px;background:#ffefcf;color:#422a06;text-align:center;font:16px/1.5 system-ui">
      Registration and sign-in are temporarily unavailable. <a style="text-decoration:underline" href="/">Return to BuildWisely</a>
    </div>
    <fieldset disabled style="min-width:0;border:0;padding:0;margin:0"><div id="root"></div></fieldset>`;
    writeFileSync(file, html.replace('<div id="root"></div>', notice));
  }
}
