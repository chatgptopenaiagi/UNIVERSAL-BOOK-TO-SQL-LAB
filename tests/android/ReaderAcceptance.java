package com.freebiblereader.tests;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import com.chaquo.python.Python;
import java.io.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.MediaStore;
import android.content.ContentValues;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.concurrent.*;
import org.json.JSONObject;
import com.freebiblereader.android.PlatformAdapter;

/** Local test companion. Loads only the bundled, developer-authored acceptance test. */
public class ReaderAcceptance extends Instrumentation {
    private Bundle args;
    public void onCreate(Bundle args) { super.onCreate(args); this.args=args; start(); }

    private File stage(String name) throws IOException {
        File target=new File(getTargetContext().getCacheDir(),name);
        try (InputStream src=getContext().getAssets().open(name); OutputStream dst=new FileOutputStream(target)) {
            byte[] buf=new byte[65536]; int n;
            while((n=src.read(buf))!=-1) dst.write(buf,0,n);
        }
        return target;
    }

    private boolean choose(AccessibilityNodeInfo node,String label) {
        if(node==null) return false;
        if(label.contentEquals(node.getText()==null?"":node.getText()) ||
           label.contentEquals(node.getContentDescription()==null?"":node.getContentDescription())) {
            for(AccessibilityNodeInfo n=node;n!=null;n=n.getParent())
                if(n.isClickable() && n.performAction(AccessibilityNodeInfo.ACTION_CLICK)) return true;
        }
        for(int i=0;i<node.getChildCount();i++) if(choose(node.getChild(i),label)) return true;
        return false;
    }

    private File pick(File edition) throws Exception {
        Context context=getTargetContext();
        String label="UBSL-"+System.currentTimeMillis()+".sqlite";
        ContentValues metadata=new ContentValues();
        metadata.put(MediaStore.Downloads.DISPLAY_NAME,label);
        metadata.put(MediaStore.Downloads.MIME_TYPE,"application/octet-stream");
        Uri uri=context.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,metadata);
        ExecutorService worker=Executors.newSingleThreadExecutor();
        try {
            try(InputStream input=new FileInputStream(edition);
                OutputStream output=context.getContentResolver().openOutputStream(uri)) {
                byte[] buf=new byte[65536];int n;while((n=input.read(buf))!=-1)output.write(buf,0,n);
            }
            Future<String> picked=worker.submit(()->PlatformAdapter.invoke("picker.open","{}"));
            for(int i=0;i<70 && !picked.isDone();i++){
                Thread.sleep(500);
                AccessibilityNodeInfo tree=getUiAutomation().getRootInActiveWindow();
                if(choose(tree,label))continue;
                if(i==6)choose(tree,"Show roots");
                if(i==10)choose(tree,"Downloads");
            }
            JSONObject reply=new JSONObject(picked.get(5,TimeUnit.SECONDS));
            if(!label.equals(reply.optString("filename")))throw new IOException("Picker returned a different document");
            return new File(reply.getString("path"));
        } finally {
            worker.shutdownNow();
            context.getContentResolver().delete(uri,null,null);
        }
    }

    public void onStart() {
        Bundle result=new Bundle();
        try {
            Context target=getTargetContext();
            Intent launch=target.getPackageManager().getLaunchIntentForPackage(target.getPackageName());
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivitySync(launch);
            File test=stage("reader_acceptance.py");
            File edition=stage("edition.sqlite");
            long timeout=System.currentTimeMillis()+180000;
            boolean ready=false;
            while(System.currentTimeMillis()<timeout) {
                if(Python.isStarted()) {
                    try {
                        Object server=Python.getInstance().getModule("free_bible_reader.android_runtime").get("_server");
                        ready=server!=null && !server.toString().equals("None");
                    } catch(Exception ignored) {}
                }
                if(ready) break;
                Thread.sleep(500);
            }
            if(!ready) throw new IOException("Application-private session did not initialize");
            if("picker".equals(args.getString("mode"))) edition=pick(edition);
            Python py=Python.getInstance();
            String value=py.getModule("runpy").callAttr("run_path",test.getAbsolutePath())
                .asMap().get(com.chaquo.python.PyObject.fromJava("verify"))
                .call(edition.getAbsolutePath(),args.getString("mode","import")).toString();
            result.putString("receipt",value);
            finish(Activity.RESULT_OK,result);
        } catch(Throwable e) {
            result.putString("error",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,result);
        }
    }
}
