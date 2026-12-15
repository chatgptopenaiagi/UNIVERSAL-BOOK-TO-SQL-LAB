import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.json.JSONObject;

/** Read the portable database on Android using the platform SQLite library. */
public class BookLabOffline {
    private static String hex(byte[] value) {
        StringBuilder text=new StringBuilder();
        for(byte b:value) text.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
        return text.toString();
    }
    public static void main(String[] args) throws Exception {
        SQLiteDatabase db=SQLiteDatabase.openDatabase(args[0],null,SQLiteDatabase.OPEN_READONLY);
        JSONObject result=new JSONObject();
        int count=0, mismatches=0;
        MessageDigest sha=MessageDigest.getInstance("SHA-256");
        try(Cursor c=db.rawQuery("SELECT text,text_sha256 FROM Verse ORDER BY sort_order",null)) {
            while(c.moveToNext()){
                count++;
                if(!hex(sha.digest(c.getString(0).getBytes(StandardCharsets.UTF_8))).equals(c.getString(1))) mismatches++;
            }
        }
        result.put("rows",count);
        result.put("mismatches",mismatches);
        try(Cursor c=db.rawQuery("SELECT text FROM Verse WHERE book='John' AND chapter='3' AND verse='16'",null)){
            if(c.moveToFirst()) result.put("john_3_16",c.getString(0));
        }
        try(Cursor c=db.rawQuery("SELECT count(*) FROM VerseSearch WHERE VerseSearch MATCH 'beginning'",null)){
            c.moveToFirst();result.put("fts5_hits",c.getInt(0));
        }catch(android.database.SQLException e){result.put("fts5_error",e.getMessage());}
        db.close();
        System.out.println(result.toString());
        if(count==0 || mismatches>0) System.exit(1);
    }
}
