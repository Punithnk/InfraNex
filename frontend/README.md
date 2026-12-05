# InfraNex frontend

React/Vite frontend for the InfraNex API.

## Commands

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## Local configuration

`VITE_API_URL` is embedded at build time. During local development it defaults to `http://127.0.0.1:8000`; in production it must be set to the public backend base URL. Docker Compose builds it as `/api` so nginx can proxy same-origin API traffic.

```powershell
npm install
npm run dev
npm run lint
npm run build
npm run preview
```

For the complete stack, run `docker compose up --build` from the repository root and open http://localhost:8080. For Netlify setup, see the deployment instructions in the repository [README](../README.md#deploy-the-frontend-to-netlify).

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and Oxlint's TypeScript related rules in your project.
