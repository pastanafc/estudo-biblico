package br.fp.meusestudos;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.net.Uri;
import android.os.Bundle;
import android.os.Message;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Meus Estudos — abre o aplicativo de estudos do Claude em tela cheia.
 * Páginas do Claude ficam dentro do app; links externos (Planalto, STF, STJ…)
 * abrem no navegador do aparelho.
 */
public class MainActivity extends Activity {

    static final String URL_APP = "https://claude.ai/artifact/U9xEAtxoDKGZyufsC59t1T";
    static final int NAVY = Color.parseColor("#0D1B3E");
    static final int GOLD = Color.parseColor("#C9A84C");
    static final int ARQUIVO = 7;

    WebView web;
    View erro;
    ProgressBar barra;
    ImageView capa;
    long inicio;
    boolean capaFora = false;
    ValueCallback<Uri[]> escolha;

    @Override
    protected void onCreate(Bundle estado) {
        super.onCreate(estado);
        FrameLayout raiz = new FrameLayout(this);
        raiz.setBackgroundColor(NAVY);

        web = new WebView(this);
        web.setBackgroundColor(NAVY);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setSupportMultipleWindows(true);
        s.setJavaScriptCanOpenWindowsAutomatically(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setUserAgentString(s.getUserAgentString() + " MeusEstudosApp/1.0");

        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        cm.setAcceptThirdPartyCookies(web, true);

        web.setWebViewClient(new Cliente());
        web.setWebChromeClient(new Cromo());

        barra = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        barra.setMax(100);
        barra.setProgressTintList(android.content.res.ColorStateList.valueOf(GOLD));
        FrameLayout.LayoutParams lb = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(3), Gravity.TOP);

        erro = telaErro();
        erro.setVisibility(View.GONE);

        raiz.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        raiz.addView(erro, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        raiz.addView(barra, lb);

        // Tela de abertura com a capa do escritório
        capa = new ImageView(this);
        capa.setImageResource(R.drawable.capa);
        capa.setScaleType(ImageView.ScaleType.FIT_CENTER);
        capa.setBackgroundColor(Color.parseColor("#041A3C"));
        raiz.addView(capa, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        inicio = System.currentTimeMillis();
        capa.postDelayed(new Runnable() { public void run() { tirarCapa(); } }, 8000);
        setContentView(raiz);

        if (estado != null) { web.restoreState(estado); capaFora = true; capa.setVisibility(View.GONE); }
        else web.loadUrl(URL_APP);
    }

    void tirarCapa() {
        if (capaFora) return;
        long falta = 1800 - (System.currentTimeMillis() - inicio);
        if (falta > 0) { capa.postDelayed(new Runnable() { public void run() { tirarCapa(); } }, falta); return; }
        capaFora = true;
        capa.animate().alpha(0f).setDuration(450).withEndAction(new Runnable() {
            public void run() { capa.setVisibility(View.GONE); }
        }).start();
    }

    int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    View telaErro() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER);
        l.setBackgroundColor(NAVY);
        l.setPadding(dp(32), dp(32), dp(32), dp(32));
        TextView t = new TextView(this);
        t.setText("Sem conexão com a internet.\n\nO Meus Estudos precisa de internet para abrir as leis e salvar seu progresso na conta Claude.");
        t.setTextColor(Color.parseColor("#F3F6FC"));
        t.setTextSize(17);
        t.setGravity(Gravity.CENTER);
        Button b = new Button(this);
        b.setText("Tentar novamente");
        b.setTextColor(NAVY);
        b.setBackgroundColor(GOLD);
        b.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { erro.setVisibility(View.GONE); web.reload(); }
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(24);
        l.addView(t);
        l.addView(b, lp);
        return l;
    }

    /** Páginas do Claude (e o login) ficam no app; o resto vai para o navegador. */
    static boolean interno(Uri u) {
        if (u == null) return true;
        String esquema = u.getScheme() == null ? "" : u.getScheme();
        if (esquema.equals("about") || esquema.equals("blob") || esquema.equals("data") || esquema.equals("javascript")) return true;
        String host = u.getHost() == null ? "" : u.getHost().toLowerCase();
        return host.equals("claude.ai") || host.endsWith(".claude.ai")
            || host.endsWith("claudeusercontent.com") || host.endsWith("claude.site")
            || host.equals("anthropic.com") || host.endsWith(".anthropic.com");
    }

    void abrirFora(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Nenhum aplicativo para abrir este link.", Toast.LENGTH_SHORT).show();
        }
    }

    boolean online() {
        ConnectivityManager c = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        NetworkInfo n = c == null ? null : c.getActiveNetworkInfo();
        return n != null && n.isConnected();
    }

    class Cliente extends WebViewClient {
        /* Android 6 e anteriores: só chamado para a página principal. */
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, String url) {
            return decidir(Uri.parse(url), true);
        }

        /* Android 7+: sobrescreve o método de API 24 (sem @Override por compilar contra a API 23). */
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            return decidir(r.getUrl(), r.isForMainFrame());
        }

        boolean decidir(Uri u, boolean principal) {
            if (!principal || interno(u)) return false;
            String e = u.getScheme() == null ? "" : u.getScheme();
            if (e.equals("http") || e.equals("https") || e.equals("mailto") || e.equals("tel") || e.equals("intent")) {
                abrirFora(u);
                return true;
            }
            return true;
        }

        @Override
        public void onPageStarted(WebView v, String url, Bitmap f) { barra.setVisibility(View.VISIBLE); }

        @Override
        public void onPageFinished(WebView v, String url) {
            barra.setVisibility(View.GONE);
            CookieManager.getInstance().flush();
            tirarCapa();
        }

        @Override
        public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (r.isForMainFrame() && !online()) erro.setVisibility(View.VISIBLE);
        }
    }

    class Cromo extends WebChromeClient {
        @Override
        public void onProgressChanged(WebView v, int p) {
            barra.setProgress(p);
            barra.setVisibility(p < 100 ? View.VISIBLE : View.GONE);
        }

        /** Janelas novas (target=_blank): Claude no app, o resto no navegador. */
        @Override
        public boolean onCreateWindow(WebView v, boolean dialogo, boolean gesto, Message msg) {
            final WebView temp = new WebView(MainActivity.this);
            temp.setWebViewClient(new WebViewClient() {
                boolean feito = false;
                void enviar(Uri u) {
                    if (feito) return;
                    feito = true;
                    if (interno(u)) web.loadUrl(u.toString()); else abrirFora(u);
                    temp.destroy();
                }
                @Override
                public boolean shouldOverrideUrlLoading(WebView w, String url) { enviar(Uri.parse(url)); return true; }
                public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest r) { enviar(r.getUrl()); return true; }
                @Override
                public void onPageStarted(WebView w, String url, Bitmap f) { if (url != null && !url.equals("about:blank")) { w.stopLoading(); enviar(Uri.parse(url)); } }
            });
            WebView.WebViewTransport t = (WebView.WebViewTransport) msg.obj;
            t.setWebView(temp);
            msg.sendToTarget();
            return true;
        }

        /** Seleção de arquivos (ex.: importar backup). */
        @Override
        public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
            if (escolha != null) escolha.onReceiveValue(null);
            escolha = cb;
            try {
                startActivityForResult(p.createIntent(), ARQUIVO);
            } catch (ActivityNotFoundException e) {
                escolha = null;
                return false;
            }
            return true;
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent dados) {
        if (req == ARQUIVO && escolha != null) {
            escolha.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, dados));
            escolha = null;
        } else super.onActivityResult(req, res, dados);
    }

    @Override
    public void onBackPressed() {
        if (erro.getVisibility() == View.VISIBLE) { finish(); return; }
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onPause() {
        super.onPause();
        CookieManager.getInstance().flush();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }
}
