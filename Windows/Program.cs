using System.Diagnostics;
using System.IO.Compression;
using System.Net;
using System.Net.NetworkInformation;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json.Nodes;

class Home : Form {
    static readonly string root=AppContext.BaseDirectory;
    static readonly string data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"BaleLAN");
    static string Hash(string file) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(file))).ToLowerInvariant();
    readonly Label status=new(){Width=460,Height=84,ForeColor=Color.DarkSlateGray};
    readonly TextBox host=new(){Width=270,PlaceholderText="Host's private IPv4 address"};
    readonly NumericUpDown port=new(){Minimum=1,Maximum=65535,Value=1080,Width=112};
    readonly FlowLayoutPanel panel=new(){Dock=DockStyle.Fill,AutoScroll=true,FlowDirection=FlowDirection.TopDown,WrapContents=false,Padding=new Padding(24)};
    void TextRow(string text,int height=48) => panel.Controls.Add(new Label{Text=text,Width=460,Height=height});
    void ActionRow(string text,Func<Task> action){
        var btn=new Button{Text=text,Width=448,Height=43,FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(15,90,88),ForeColor=Color.White};
        btn.Click+=async (_,_)=>{panel.Enabled=false;try{await action();}catch(Exception e){status.Text=e.Message;MessageBox.Show(e.Message,"BaleLAN");}finally{panel.Enabled=true;}};
        panel.Controls.Add(btn);
    }
    static void Open(string file,string args="") => Process.Start(new ProcessStartInfo(file,args){UseShellExecute=true});
    public Home(){
        Text="BaleLAN   /   Windows preview";
        Font=new Font("Segoe UI",11);
        ClientSize=new Size(536,740);
        AutoScaleMode=AutoScaleMode.Dpi;
        BackColor=Color.White;
        Controls.Add(panel);
        panel.Controls.Add(new Label{Text="BaleLAN",Font=new Font("Segoe UI",24,FontStyle.Bold),AutoSize=true});
        TextRow("HOST    /    Connect to a friend running BaleVPN.\nKeep the SOCKS port below in sync with BaleVPN.",56);
        ActionRow("1    Open BaleVPN",()=>{
            string exe=Path.Combine(root,"BaleVPN.exe");
            if(Hash(exe)!="1b9927f792ff4a77ef5615530d459b7288087fa1abc1eb14324bd99193717a71") throw new Exception("BaleVPN.exe did not match the packaged version.");
            Open(exe,"--config-dir \""+data+"\" client");
            status.Text="Sign in, select your friend and connect. Keep BaleVPN open.";
            return Task.CompletedTask;
        });
        TextRow("SOCKS port   •   Only use trusted networks. The upstream proxy listens on all IPv4 interfaces without a password.",60);
        panel.Controls.Add(port);
        ActionRow("2    Prepare a sharing adapter",()=>Start(true));
        ActionRow("3    Open network adapters for sharing",()=>{Open("ncpa.cpl");return Task.CompletedTask;});
        TextRow("Read START HERE before enabling sharing. Windows requires a manual connection sharing step. Ordinary Mobile Hotspot alone can expose your direct internet.",86);
        TextRow("GUEST    /    Connect to a trusted LAN proxy instead.",32);
        panel.Controls.Add(host);
        ActionRow("Start guest VPN for this PC",()=>Start(false));
        TextRow("IPv4 TCP only. Close the sing-box console with Ctrl+C to stop. Disable sharing first. Use one mode at a time.",60);
        panel.Controls.Add(status);
        status.Text="Local addresses: "+string.Join(", ",NetworkInterface.GetAllNetworkInterfaces().Where(n=>n.OperationalStatus==OperationalStatus.Up).SelectMany(n=>n.GetIPProperties().UnicastAddresses).Select(a=>a.Address).Where(Private));
    }
    static bool Private(IPAddress ip){
        var b=ip.GetAddressBytes();
        return b.Length==4 && (b[0]==10 || b[0]==192&&b[1]==168 || b[0]==172&&b[1]>=16&&b[1]<=31);
    }
    async Task Start(bool sharing){
        var addr=IPAddress.Loopback;
        if(!sharing && (!IPAddress.TryParse(host.Text.Trim(),out addr)||!Private(addr)||addr.ToString()!=host.Text.Trim())) throw new Exception("Enter a private IPv4 address, for example 192.168.1.25.");
        if(sharing){
            using var tcp=new System.Net.Sockets.TcpClient();
            await tcp.ConnectAsync(addr,(int)port.Value).WaitAsync(TimeSpan.FromSeconds(3));
            var stream=tcp.GetStream();
            await stream.WriteAsync(new byte[]{5,1,0});
            var reply=new byte[2];
            using var timeout=new CancellationTokenSource(4000);
            await stream.ReadExactlyAsync(reply,timeout.Token);
            if(reply[0]!=5||reply[1]!=0) throw new Exception("Connect BaleVPN first and verify the port.");
        }
        const string digest="1f26cda2c91e9b295ca9d19d593bfa31cc42265638c36df7c0d24400d22eab11";
        var archive=Path.Combine(data,"sing-box-1.14.13-windows-amd64.zip");
        if(!File.Exists(archive)||Hash(archive)!=digest){
            if(MessageBox.Show("Download sing-box 1.14.13 from SagerNet on GitHub? The app checks its SHA-256 before extracting. Windows will request administrator access to create a virtual adapter.","Network component",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;
            status.Text="Downloading sing-box…";
            using var http=new HttpClient();
            var bytes=await http.GetByteArrayAsync("https://github.com/SagerNet/sing-box/releases/download/v1.14.13/sing-box-1.14.13-windows-amd64.zip");
            if(Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant()!=digest) throw new Exception("Download verification failed.");
            await File.WriteAllBytesAsync(archive,bytes);
        }
        var checkedArchive=File.ReadAllBytes(archive);
        if(Convert.ToHexString(SHA256.HashData(checkedArchive)).ToLowerInvariant()!=digest) throw new Exception("The network archive changed. Restart BaleLAN.");
        using var zip=new ZipArchive(new MemoryStream(checkedArchive));
        if(NetworkInterface.GetAllNetworkInterfaces().Any(n=>n.Name.Equals("BaleLAN",StringComparison.OrdinalIgnoreCase))) throw new Exception("BaleLAN adapter already exists. Close the previous session first.");
        var session=Directory.CreateTempSubdirectory("BaleLAN-").FullName;
        var binary=Path.Combine(session,"sing-box.exe");
        zip.Entries.Single(e=>e.Name=="libcronet.dll").ExtractToFile(Path.Combine(session,"libcronet.dll"));
        zip.Entries.Single(e=>e.Name=="sing-box.exe").ExtractToFile(binary);
        using var template=Assembly.GetExecutingAssembly().GetManifestResourceStream("BaleLAN.guest.json");
        var cfg=JsonNode.Parse(template);
        cfg["outbounds"][0]["server"]=addr.ToString();
        cfg["outbounds"][0]["server_port"]=(int)port.Value;
        var tun=cfg["inbounds"][0];
        tun["interface_name"]="BaleLAN";
        if(sharing){
            tun["auto_route"]=false;
            tun["strict_route"]=false;
            tun["address"]=new JsonArray("172.29.221.1/30");
        }
        var path=Path.Combine(session,"profile.json");
        File.WriteAllText(path,cfg.ToJsonString());
        using var process=Process.Start(new ProcessStartInfo(binary,"run -c \""+path+"\""){UseShellExecute=true,Verb="runas",WorkingDirectory=session});
        status.Text=sharing?"Adapter requested. Follow START HERE to share BaleLAN.":"Guest VPN requested. Check the console and verify the exit IP.";
    }
    [STAThread] static void Main(){
        ApplicationConfiguration.Initialize();
        Directory.CreateDirectory(data);
        Application.Run(new Home());
    }
}
