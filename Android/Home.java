package org.balelan.guide;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.widget.*;
import java.io.*;
import java.util.Scanner;

public class Home extends Activity {
    LinearLayout panel;
    EditText ip,port;
    String pending;
    int dp(int n){return (int)(getResources().getDisplayMetrics().density*n);}
    void line(String s,int size){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(0xff163445);
        t.setPadding(0,dp(10),0,dp(6));panel.addView(t);
    }
    void button(String s,final int action){
        Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextColor(0xffffffff);
        b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xff136561));
        b.setOnClickListener(new View.OnClickListener(){public void onClick(View v){act(action);}});
        panel.addView(b);
    }
    void message(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    void act(int action){
        try{
            if(action==1||action==3){
                Intent i=getPackageManager().getLaunchIntentForPackage(action==1?"ai.bale.proxy":"io.nekohasekai.sfa");
                if(i==null)i=new Intent(Intent.ACTION_VIEW,Uri.parse(action==1?"https://github.com/kookoo1sabzy/BaleVPN/releases/tag/v2.1.2":"https://github.com/SagerNet/sing-box/releases/tag/v1.14.13"));
                startActivity(i);return;
            }
            String host=ip.getText().toString().trim();
            if(!valid(host))throw new IllegalArgumentException();
            int p=Integer.parseInt(port.getText().toString().trim());
            if(p<1||p>65535)throw new IllegalArgumentException();
            try(Scanner s=new Scanner(getAssets().open("guest.json"),"UTF-8")){
                pending=s.useDelimiter("\\A").next().replace("192.168.1.10",host).replace(":1080",":"+p);
            }
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json").putExtra(Intent.EXTRA_TITLE,"BaleLAN.json"),12);
        }catch(IllegalArgumentException e){message("Enter a private IPv4 address and a port from 1 to 65535.");}
        catch(Exception e){message("Could not open that app or file. See START HERE.");}
    }
    static boolean valid(String host){
        String[] a=host.split("\\.",-1);
        if(a.length!=4)return false;
        for(String n:a)if(!n.matches("0|[1-9][0-9]{0,2}")||Integer.parseInt(n)>255)return false;
        int b=Integer.parseInt(a[1]);
        return a[0].equals("10")||a[0].equals("192")&&b==168||a[0].equals("172")&&b>=16&&b<=31;
    }
    protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("pending",pending);}
    protected void onActivityResult(int req,int result,Intent data){
        super.onActivityResult(req,result,data);
        if(req!=12||result!=RESULT_OK||data==null)return;
        try(OutputStream out=getContentResolver().openOutputStream(data.getData(),"wt")){
            out.write(pending.getBytes("UTF-8"));out.flush();message("Saved. Import BaleLAN.json as a local profile in sing-box.");
        }catch(Exception e){message("Save failed. Please choose a writable local folder.");}
    }
    public void onCreate(Bundle b){
        super.onCreate(b);
        if(b!=null)pending=b.getString("pending");
        ScrollView scroll=new ScrollView(this);
        panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(22),dp(44),dp(22),dp(54));scroll.addView(panel);setContentView(scroll);
        line("BaleLAN",32);
        line("Choose your role • Preview",16);
        line("Host a connection",23);
        line("Connect BaleVPN to your friend. Enable LAN SOCKS5 and tell guests the Wi-Fi address and port. Use a trusted, private network only. Anyone who can reach the port can use it.",16);
        button("Open or get BaleVPN",1);
        line("Join as a guest",23);
        line("Join the host’s Wi-Fi. Ask for its local IPv4 address and SOCKS port. Never enter an account password here.",16);
        ip=new EditText(this);ip.setHint("Host IP   e.g. 192.168.1.25");ip.setSingleLine();ip.setId(1);panel.addView(ip);
        port=new EditText(this);port.setInputType(InputType.TYPE_CLASS_NUMBER);port.setText("1080");port.setHint("Port");port.setId(2);panel.addView(port);
        button("1    Save guest profile",2);
        line("Import BaleLAN.json as a local profile in sing-box 1.14.13. Select it, start the VPN and confirm the Android prompt.",16);
        button("2    Open or get sing-box",3);
        line("IPv4 TCP only. Calls, games and other UDP traffic may fail. Your phone may use direct internet when the VPN stops. Keep HTTPS enabled. The host and relay can see metadata.",15);
    }
}
