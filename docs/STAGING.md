- URL: pending the first deploy
- Vercel project id: `prj_cWRprX1o5F1swWcSjZnPEdUVloXk`
- Production branch: `staging`
- Database: its own Neon project, `online-retail-sales-analysis-staging`

A push to `staging` deploys it. The deployment protection is cleared on this project on
purpose: a staging environment that answers 302 to Vercel Authentication is not something a
stranger can try, which is the point of having one.
