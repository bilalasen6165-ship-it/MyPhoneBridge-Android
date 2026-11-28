package com.bilal.myphonebridge;
import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
public class MainActivity extends AppCompatActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        EditText etIp = findViewById(R.id.etIp);
        EditText etPort = findViewById(R.id.etPort);
        Button btnConnect = findViewById(R.id.btnConnect);
        TextView tvStatus = findViewById(R.id.tvStatus);
        btnConnect.setOnClickListener(v -> {
            String ip = etIp.getText().toString().trim();
            String pStr = etPort.getText().toString().trim();
            if (ip.isEmpty() || pStr.isEmpty()) { tvStatus.setText("Status: Enter IP and Port"); return; }
            int port = Integer.parseInt(pStr);
            tvStatus.setText("Status: Connecting...");
            new Thread(() -> {
                try (Socket s = new Socket()) {
                    s.connect(new InetSocketAddress(ip, port), 5000);
                    OutputStream out = s.getOutputStream();
                    out.write("HELLO_FROM_ANDROID\n".getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    runOnUiThread(() -> tvStatus.setText("Status: Connected to " + ip + ":" + port));
                } catch (Exception e) {
                    String msg = e.getMessage() != null ? e.getMessage() : e.getClass().getSimpleName();
                    runOnUiThread(() -> tvStatus.setText("Status: Failed - " + msg));
                }
            }).start();
        });
    }
}
