package org.balelan.guide;
class Check {
 public static void main(String[] args) {
  for(String s:new String[]{"192.168.3.4","10.1.1.1","172.16.0.4","172.31.0.1"})assert Home.valid(s);
  for(String s:new String[]{"127.0.0.1","192.168.1.256","10.1.1.2.","1.1.1.1","172.32.0.1","10.0.0.01","10.1.2.3:12"})assert !Home.valid(s);
 }
}
