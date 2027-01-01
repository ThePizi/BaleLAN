import com.android.apksig.*;
import java.io.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.*;
class Sign{
 public static void main(String[] args)throws Exception{
  if(args.length==2){
   KeyStore k=KeyStore.getInstance("PKCS12");
   char[] pass=System.getenv("STOREPASS").toCharArray();
   try(InputStream in=new FileInputStream("preview.p12")){k.load(in,pass);}
   var signer=new ApkSigner.SignerConfig.Builder("preview",(PrivateKey)k.getKey("preview",pass),List.of((X509Certificate)k.getCertificate("preview"))).build();
   new ApkSigner.Builder(List.of(signer)).setInputApk(new File(args[0])).setOutputApk(new File(args[1])).setV4SigningEnabled(false).build().sign();
  }
  var r=new ApkVerifier.Builder(new File(args[args.length-1])).build().verify();
  if(!r.isVerified())throw new Exception(r.getAllErrors().toString());
  for(var c:r.getSignerCertificates())System.out.println(c.getSubjectX500Principal()+" "+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(c.getEncoded())));
 }
}
