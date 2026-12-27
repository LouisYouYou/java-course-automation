# -*- coding: utf-8 -*-
"""
JAVA共學趣｜離線 Java 教學知識庫（PPTX 深入淺出教學頁產生器使用）

每個主題（topic）包含：
- keywords   : 用來比對投影片文字的正規表示式（預設區分大小寫；開頭加 (?i) 可忽略大小寫）
- oneLiner   : 一句話重點（30 秒速記）
- plain      : 白話比喻（淺出）
- pro        : 專業解析（深入）
- flow       : 運作流程（選填，會畫成流程圖）
- uml        : UML 類別圖（選填）
- code       : 程式範例；行尾寫  //# 說明  會變成該行的逐行解說（顯示時自動移除）
- pitfalls   : 常見陷阱
- exam       : 1Z0-830（Java SE 21 Developer Professional）考點提示
- quiz       : 自我檢測題（answer 為正確選項索引，從 0 起算）
- mind       : 觀念心智圖的葉節點關鍵字
- terms      : 術語表 (英文, 中文, 說明)
- related    : 延伸主題 id

老師可以直接在此檔新增或修改主題，產生器會自動套用，不需要改其他程式。
"""

CATEGORIES = [
    {"id": "tools", "label": "開發環境與工具", "icon": "🛠"},
    {"id": "basics", "label": "語法基礎", "icon": "🧱"},
    {"id": "oop", "label": "物件導向 OOP", "icon": "🧬"},
    {"id": "api", "label": "API 與套件", "icon": "📚"},
    {"id": "gui", "label": "GUI 圖形介面（Swing）", "icon": "🖥"},
    {"id": "arch", "label": "軟體架構", "icon": "🏛"},
]

EXAM_NOTE_GUI = "Swing／GUI 元件本身**不在** 1Z0-830 考試範圍；但背後的 Lambda、函式介面、匿名類別、例外處理都是必考觀念。"

TOPICS = [
    # ------------------------------------------------------------------ tools
    {
        "id": "jdk-jre-jvm",
        "order": 10,
        "category": "tools",
        "title": "JDK／JRE／JVM 與程式執行流程",
        "en": "JDK · JRE · JVM",
        "keywords": [r"\bJ(DK|RE|VM)\b", r"\bjavac\b", r"(?i)bytecode|位元組碼", r"(?i)class\s*檔", r"(?i)如何執行\s*java"],
        "oneLiner": "javac 把 .java 編譯成 .class（bytecode），java 指令啟動 JVM 執行它：一次編譯、到處執行。",
        "plain": "JDK 像一整套廚房（含刀具＝javac 編譯器），JVM 像看得懂食譜的廚師。`.class` 是用「世界通用語」寫的食譜，不管在哪個國家（Windows、macOS、Linux），只要有廚師（JVM）就能照著做 —— 這就是 Write Once, Run Anywhere。",
        "pro": [
            "**JDK**（Java Development Kit）＝ 開發工具（`javac`、`jar`、`javadoc`、`jshell`…）＋ 執行環境；**JRE** 是執行環境；**JVM** 是真正執行 bytecode 的虛擬機。Java 11 起 Oracle 不再單獨提供 JRE 下載，直接安裝 JDK 即可。",
            "`javac Hello.java` 產生與平台無關的 `Hello.class`；`java Hello` 啟動 JVM，經過**類別載入 → 驗證 → 執行**（直譯＋JIT 即時編譯成機器碼）。",
            "Java 11 起可用 `java Hello.java` 直接執行**單一原始檔**（在記憶體中編譯，不產生 .class），很適合練習小程式。",
            "`public class` 的名稱必須與檔名一致；一個 .java 檔可以有多個類別，但最多只能有一個 `public` 頂層類別。",
        ],
        "flow": ["撰寫 Hello.java", "javac 編譯", "Hello.class（bytecode）", "java 啟動 JVM", "載入 → 驗證 → 執行"],
        "codeTitle": "Hello.java",
        "code": r"""public class Hello {                                  //# public 類別名稱必須與檔名 Hello.java 相同
    public static void main(String[] args) {          //# JVM 載入 Hello.class 後，從 main 開始執行
        System.out.println("Hello, Java 21!");
        System.out.println(System.getProperty("java.version"));   //# 印出目前 JVM 的版本號
    }
}
// 編譯：javac Hello.java   → 產生 Hello.class（bytecode）
// 執行：java Hello         → 注意不要加 .class 副檔名
// 快速：java Hello.java    → Java 11+ 單檔原始碼直接執行""",
        "pitfalls": [
            "執行時寫成 `java Hello.class` → 錯誤！`java` 後面接的是**類別名稱**，不是檔名。",
            "檔名 `hello.java` 但類別是 `public class Hello` → 編譯錯誤（Windows 不分大小寫也一樣會錯）。",
            "電腦裝了多個 JDK，`javac -version` 與 `java -version` 版本不同 → 出現 `UnsupportedClassVersionError`。",
        ],
        "exam": [
            "考題常出現「哪些檔名／類別名稱組合可以編譯」：檢查 `public` 類別與檔名是否一致。",
            "單檔原始碼啟動（`java Hello.java`）屬於 Packaging and Deploying Java Code 範圍的常識題。",
        ],
        "quiz": [
            {"q": "執行 `javac Hello.java` 之後會產生什麼？", "options": ["Hello.exe 執行檔", "Hello.class 位元組碼（bytecode）檔", "Hello.jar 壓縮檔", "直接在主控台印出結果"], "answer": 1,
             "explain": "javac 是編譯器，把原始碼編譯成與平台無關的 bytecode（.class），再由 java 指令啟動 JVM 執行。"},
            {"q": "下列何者負責「實際執行」bytecode？", "options": ["javac", "JVM", "javadoc", "Eclipse"], "answer": 1,
             "explain": "JVM（Java Virtual Machine）負責載入、驗證並執行 bytecode；javac 只負責編譯。"},
        ],
        "mind": ["javac 編譯 → .class", "java 啟動 JVM", "一次編譯到處執行", "public 類別 = 檔名"],
        "terms": [("JVM", "Java 虛擬機", "執行 bytecode 的執行環境，讓 Java 跨平台"), ("Bytecode", "位元組碼", "javac 編譯後、與平台無關的中間碼（.class）")],
        "related": ["main-method"],
    },
    {
        "id": "eclipse-project",
        "order": 20,
        "category": "tools",
        "title": "Eclipse 專案結構：Project → Package → Class",
        "en": "Eclipse IDE Workflow",
        "keywords": [r"(?i)\beclipse\b", r"(?i)java\s+project", r"(?i)\bworkspace\b", r"專案", r"(?i)file\s*→\s*new"],
        "oneLiner": "Eclipse 以 Workspace 管理多個 Project；Project 的 src 底下用 Package 分類，Package 裡才放 Class。",
        "plain": "Workspace 是你的書櫃、Project 是一本書、Package 是章節、Class 是一頁頁內容。Eclipse 會在你打字時即時檢查錯字（自動編譯），存檔就編好，一鍵就能執行。",
        "pro": [
            "建立順序：**File → New → Java Project** → 在 `src` 按右鍵 **New → Package**（命名用小寫、反向網域，例如 `com.javaings.shop`）→ 在 Package 按右鍵 **New → Class**。",
            "建 Class 時勾選 `public static void main(String[] args)`，就會產生可執行的「Main Class」；沒勾的是一般 Class（只負責定義資料與功能）。",
            "Package 對應實體資料夾：`com.javaings.shop` ＝ `src/com/javaings/shop/`，且 `.java` 檔第一行必須是 `package com.javaings.shop;`。",
            "建立專案時若勾選產生 `module-info.java`，專案就變成**模組化**專案：要使用 Swing 必須加上 `requires java.desktop;`，否則 `javax.swing` 無法存取。",
            "必學快捷鍵：`Ctrl+Space` 自動完成、`Ctrl+Shift+O` 整理 import、`Ctrl+Shift+F` 格式化、`Ctrl+F11` 執行。",
        ],
        "flow": ["File → New → Java Project", "src → New → Package", "Package → New → Class", "勾選 main 產生 Main Class", "Ctrl + F11 執行"],
        "codeTitle": "ShopApp.java",
        "code": r"""package com.javaings.shop;                  //# 必須是第一個敘述；對應資料夾 src/com/javaings/shop/

import java.time.LocalDate;                 //# import 寫在 package 之後、class 之前

public class ShopApp {                      //# New → Class 時勾選 main，Eclipse 會產生這個骨架
    public static void main(String[] args) {
        System.out.println("今天是 " + LocalDate.now());   //# Ctrl + F11 = Run As → Java Application
    }
}""",
        "pitfalls": [
            "把 Class 直接建在 `default package`：小練習可以，但正式專案與 WindowBuilder 範例都建議放進具名 Package。",
            "`module-info.java` 存在卻沒寫 `requires java.desktop;` → 出現「The type javax.swing.JFrame is not accessible」。解法：加上 requires，或刪除 module-info.java。",
            "從別處複製 .java 檔進來，但 `package` 宣告與資料夾不符 → 編譯錯誤。",
        ],
        "exam": [
            "`package` → `import` → 類別宣告 的先後順序是基本考點。",
            "`module-info.java` 的 `requires`／`exports` 屬於 Packaging and Deploying Java Code（模組）考試範圍。",
        ],
        "quiz": [
            {"q": "Eclipse 專案中若有 module-info.java，Swing 程式最可能遇到什麼問題？", "options": ["無法存檔", "javax.swing 無法存取（需加 requires java.desktop;）", "main 方法消失", "中文變亂碼"], "answer": 1,
             "explain": "模組化專案只能使用 module-info 中 requires 的模組；Swing 位在 java.desktop 模組。"},
            {"q": "`package` 宣告在 .java 檔中應位於何處？", "options": ["class 宣告之後", "import 之後", "檔案的第一個敘述（註解除外）", "任何位置都可以"], "answer": 2,
             "explain": "順序固定為 package → import → 類別宣告。"},
        ],
        "mind": ["Workspace / Project", "src → Package → Class", "Main Class（勾 main）", "module-info 要 requires", "Ctrl+F11 執行"],
        "terms": [("Workspace", "工作區", "Eclipse 存放多個專案與設定的資料夾"), ("Package", "套件", "用來分類類別的命名空間，對應資料夾結構")],
        "related": ["java-api-import"],
    },
    # ------------------------------------------------------------------ basics
    {
        "id": "main-method",
        "order": 30,
        "category": "basics",
        "title": "main 方法：程式進入點",
        "en": "The main Method",
        "keywords": [r"(?<![A-Za-z])main(?![A-Za-z])", r"(?i)\bmain\s+class\b", r"程式進入點", r"動態\s*class"],
        "oneLiner": "JVM 一律從 `public static void main(String[] args)` 開始執行；沒有 main 的類別不能直接執行。",
        "plain": "main 就像大樓的正門：不管大樓裡有多少房間（類別、方法），JVM 一定從正門進去，而且正門的規格是固定的 —— 公開（public）、不用先建物件就能進（static）、不回傳（void）、可以收參數（String[] args）。",
        "pro": [
            "`static`：JVM 呼叫 main 時還沒有任何物件，所以 main 必須屬於類別本身。",
            "合法變化：修飾字順序可交換（`static public`）、參數可寫 `String... args` 或 `String args[]`、參數名稱可自訂、可加 `final`。",
            "`args` 永遠不會是 null：沒帶參數時是長度 0 的陣列。`java MainDemo A B` → `args[0]` 是 `\"A\"`。",
            "Java 21 的「實例 main 方法／未命名類別」（JEP 445）只是**預覽功能**，需要 `--enable-preview`，不在 1Z0-830 範圍。",
        ],
        "codeTitle": "MainDemo.java",
        "code": r"""public class MainDemo {
    public static void main(String[] args) {          //# 標準寫法：public + static + void + String[]
        System.out.println("參數個數：" + args.length);    //# 沒帶參數時 args 是長度 0 的陣列，不是 null
        for (String a : args) {
            System.out.println("收到參數：" + a);
        }
    }
    // static public void main(String... args)   ← 合法：修飾字順序可換、可用 varargs
    // public static void main(String args[])     ← 合法：C 風格陣列宣告
    // public void main(String[] args)            ← 標準模式下不是進入點（缺 static）
}""",
        "pitfalls": [
            "把 `String[]` 寫成 `string[]`（小寫）→ 編譯錯誤，Java 區分大小寫。",
            "main 寫成 `private` 或少了 `static`：可以編譯，但執行時 JVM 找不到進入點。",
        ],
        "exam": ["考題常列出 4～5 種 main 寫法，要你挑出「可以作為進入點」的選項。", "`args.length` 與命令列參數的對應是常見陷阱題。"],
        "quiz": [
            {"q": "下列哪一個 main 宣告「不能」作為 Java 21 標準（非預覽）模式的進入點？", "options": ["public static void main(String[] args)", "static public void main(String... args)", "public static void main(String args[])", "public void main(String[] args)"], "answer": 3,
             "explain": "缺少 static。實例 main 只是 Java 21 的預覽功能，需要 --enable-preview。"},
            {"q": "執行 `java MainDemo` 未帶任何參數時，args.length 為？", "options": ["null", "0", "1", "拋出例外"], "answer": 1,
             "explain": "args 會是長度 0 的空陣列，不會是 null。"},
        ],
        "mind": ["public static void", "String[] args", "args 不會是 null", "Main Class 才能執行"],
        "terms": [("Entry Point", "程式進入點", "JVM 開始執行的方法，即 main")],
        "related": ["jdk-jre-jvm"],
    },
    {
        "id": "data-types",
        "order": 40,
        "category": "basics",
        "title": "資料型別與轉型",
        "en": "Primitive Types & Casting",
        "keywords": [r"(?i)data\s*type|datatype", r"資料類型|資料型別|型別", r"(?i)\bprimitive\b", r"轉型"],
        "oneLiner": "8 種基本型別存「值」、其餘都是參照型別存「位址」；小轉大自動放寬，大轉小必須強制轉型。",
        "plain": "基本型別像不同大小的杯子：byte 是小酒杯、int 是馬克杯、long 是水壺。小杯倒進大杯（放寬）一定裝得下；大杯倒進小杯（窄化）可能會溢出，所以 Java 要你自己寫 `(int)` 表示「後果我負責」。",
        "pro": [
            "8 種基本型別：`byte`、`short`、`int`、`long`、`float`、`double`、`char`、`boolean`；`String` 是參照型別，不是基本型別。",
            "整數字面值預設 `int`、浮點字面值預設 `double`：`long` 超過 int 範圍要加 `L`，`float` 要加 `f`。",
            "運算時會**數值提升**：`byte`、`short`、`char` 先變 `int`；兩邊型別不同時往較大的型別靠攏。整數 ÷ 整數仍是整數。",
            "強制轉型 `(int) 3.99` 是**截斷**（得 3）不是四捨五入；整數溢位不會報錯，而是繞回（`Integer.MAX_VALUE + 1` 變成最小值）。",
        ],
        "codeTitle": "TypeDemo.java",
        "code": r"""public class TypeDemo {
    public static void main(String[] args) {
        int a = 7, b = 2;
        System.out.println(a / b);          //# 整數 ÷ 整數 = 整數：3（小數直接捨去）
        System.out.println(a / 2.0);        //# 一邊是 double 就提升為 double：3.5
        long big = 3_000_000_000L;          //# 超過 int 範圍要加 L；底線只增加可讀性
        float f = 3.14f;                    //# 浮點字面值預設是 double，給 float 要加 f
        double d = a;                       //# 小 → 大：自動放寬（widening）
        int back = (int) 3.99;              //# 大 → 小：必須強制轉型，截斷成 3
        char c = 'A';
        System.out.println(c + 1);          //# char 參與運算先變 int：66
        System.out.println((char) (c + 1)); //# 轉回 char 才會印出 B
        System.out.println(big + " " + f + " " + d + " " + back);
    }
}""",
        "pitfalls": ["`float f = 3.14;` → 編譯錯誤（double 不能直接給 float）。", "`(int) 3.99` 得到 3，不是 4。", "`byte x = 10; x = x + 1;` → 編譯錯誤，`x + 1` 是 int；但 `x += 1;` 可以（隱含轉型）。"],
        "exam": ["Handling Numeric Values：數值提升、隱含轉型（`+=`）、溢位是高頻考點。", "`var` 區域變數型別推斷：`var x = 10;` 推斷為 int，且 `var` 不能用在欄位。"],
        "quiz": [
            {"q": "`System.out.println(7 / 2);` 輸出？", "options": ["3.5", "3", "4", "編譯錯誤"], "answer": 1, "explain": "兩個 int 相除結果仍是 int，小數部分直接捨去。"},
            {"q": "`float f = 3.14;` 的結果？", "options": ["正常編譯", "編譯錯誤：double 不能直接指定給 float", "執行期例外", "f 等於 3"], "answer": 1, "explain": "浮點字面值預設為 double，需寫成 3.14f 或強制轉型。"},
        ],
        "mind": ["8 種基本型別", "字面值：int / double", "放寬自動、窄化強制", "整數除法捨去小數"],
        "terms": [("Widening", "放寬轉型", "小範圍型別自動轉成大範圍型別"), ("Casting", "強制轉型", "以 (型別) 明確轉換，可能遺失資料")],
        "related": ["wrapper-class"],
    },
    {
        "id": "scanner-input",
        "order": 50,
        "category": "basics",
        "title": "Scanner 鍵盤輸入",
        "en": "java.util.Scanner",
        "keywords": [r"\bScanner\b", r"鍵盤輸入", r"\bnext(Int|Line|Double)\b"],
        "oneLiner": "Scanner 把 System.in 包裝成方便的讀取器；nextInt() 後接 nextLine() 要先吃掉殘留的換行。",
        "plain": "Scanner 像櫃檯點餐員，把顧客（鍵盤）說的話一段一段聽寫下來；`nextInt()` 只聽數字，顧客最後按的 Enter 還留在櫃檯上，下一個 `nextLine()` 會先撿到它 —— 於是讀到空字串。",
        "pro": [
            "`next()` 讀到空白為止；`nextLine()` 讀整行（含空白），並吃掉換行；`nextInt()`／`nextDouble()` 只讀數字。",
            "輸入不是數字卻呼叫 `nextInt()` → `InputMismatchException`；可先用 `hasNextInt()` 檢查。",
            "`sc.close()` 會連帶關閉 `System.in`，之後整個程式都不能再讀鍵盤。",
        ],
        "codeTitle": "ScannerDemo.java",
        "code": r"""import java.util.Scanner;

public class ScannerDemo {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);     //# 把鍵盤（標準輸入流）包成讀取器
        System.out.print("請輸入年齡：");
        int age = sc.nextInt();                  //# 只讀走數字，Enter 的換行還留在緩衝區
        sc.nextLine();                           //# 先吃掉殘留換行，否則下一行會讀到空字串
        System.out.print("請輸入全名：");
        String name = sc.nextLine();             //# 讀整行（可含空白）；next() 只讀到空白為止
        System.out.println(name + " 今年 " + age + " 歲");
        sc.close();                              //# 關閉 Scanner 也會關閉 System.in
    }
}""",
        "pitfalls": ["nextInt() 後直接 nextLine() 讀到空字串。", "在迴圈中重複 `new Scanner(System.in)` 又 close → 第二次讀取丟出 `NoSuchElementException`。"],
        "exam": ["Scanner 本身考得少；Using Java I/O API 範圍更常考 `BufferedReader`、`Files`。"],
        "quiz": [
            {"q": "先呼叫 nextInt() 再呼叫 nextLine()，nextLine() 常讀到空字串的原因？", "options": ["Scanner 壞掉", "nextInt() 沒有讀走 Enter 留下的換行字元", "nextLine() 只能讀數字", "必須先 close()"], "answer": 1,
             "explain": "nextInt() 只讀數字，換行字元留在緩衝區，nextLine() 一讀到換行就結束。"},
        ],
        "mind": ["next / nextLine / nextInt", "殘留換行陷阱", "hasNextInt() 先檢查"],
        "terms": [("Standard Input", "標準輸入", "System.in，預設來源是鍵盤")],
        "related": [],
    },
    {
        "id": "if-switch",
        "order": 60,
        "category": "basics",
        "title": "條件判斷：if 與 switch",
        "en": "if / switch",
        "keywords": [r"(?<![A-Za-z])(if|switch)(?![A-Za-z])", r"條件判斷|條件式|分支"],
        "oneLiner": "if-else if 由上而下第一個成立就停；Java 21 的 switch 運算式用箭頭、不貫穿、還能比對型別。",
        "plain": "if 像一道道關卡由上往下檢查，第一個通過就進去、後面不看；switch 像電梯按鈕，按幾號就直達幾樓。",
        "pro": [
            "多級門檻要**由高往低**寫：先判斷 `>= 100` 再判斷 `>= 50`，否則大數量會先被低門檻攔截。",
            "傳統 `case 1:` 沒寫 `break` 會**貫穿**（fall-through）到下一個 case；箭頭 `case 1 ->` 不會貫穿。",
            "switch **運算式**（`int fee = switch(...) {...};`）必須涵蓋所有可能值（exhaustive），通常需要 `default`；區塊中用 `yield` 回傳值。",
            "Java 21 正式支援 switch 的**型別樣式比對**與 `when` 守衛條件：`case Integer i when i > 40 ->`。",
        ],
        "codeTitle": "SwitchDemo.java",
        "code": r"""public class SwitchDemo {
    public static void main(String[] args) {
        int score = 85;
        String level;
        if (score >= 90) {                       //# 多級門檻：由高往低判斷
            level = "A";
        } else if (score >= 80) {
            level = "B";
        } else {
            level = "C";
        }
        int delivery = 2;
        int fee = switch (delivery) {            //# switch 運算式：箭頭語法不貫穿，可直接產生值
            case 1 -> 0;
            case 2 -> 150;
            default -> 300;                      //# 運算式必須涵蓋所有情況（exhaustive）
        };
        Object o = 42;
        String desc = switch (o) {               //# Java 21：switch 型別樣式比對 + when 守衛
            case Integer i when i > 40 -> "大於 40 的整數 " + i;
            case Integer i -> "整數 " + i;
            case String s -> "字串 " + s;
            default -> "其他型別";
        };
        System.out.println(level + " / 運費 " + fee + " / " + desc);
    }
}""",
        "pitfalls": ["傳統 switch 忘了 `break` 造成貫穿。", "條件寫成 `if (x = 5)` → 編譯錯誤（int 不是 boolean），比較要用 `==`。", "樣式比對時把範圍大的 `case Object o` 放前面 → 編譯錯誤（dominance）。"],
        "exam": ["Controlling Program Flow：switch 運算式、`yield`、樣式比對與 dominance 規則是 Java 21 重點。", "記得 switch 可用的型別：int 相容型別、String、enum，以及 Java 21 的任意參照型別樣式。"],
        "quiz": [
            {"q": "`int fee = switch (d) { case 1 -> 0; case 2 -> 150; };`（d 為 int）會？", "options": ["正確編譯", "編譯錯誤：沒有涵蓋所有情況（缺 default）", "執行期回傳 0", "會貫穿到 case 2"], "answer": 1,
             "explain": "switch 運算式必須 exhaustive；int 有很多可能值，所以需要 default。"},
            {"q": "`if (q >= 50) {...} else if (q >= 100) {...}`，q = 120 時會進入？", "options": ["q >= 50 的區塊", "q >= 100 的區塊", "兩個都進入", "都不進入"], "answer": 0,
             "explain": "第一個成立的條件就停止，所以門檻要由高往低寫。"},
        ],
        "mind": ["由高往低判斷門檻", "break 防貫穿", "switch 運算式 ->", "Java 21 樣式比對"],
        "terms": [("Fall-through", "貫穿", "case 沒有 break 時繼續執行下一個 case"), ("Pattern Matching", "樣式比對", "依型別與條件分流並同時取出變數")],
        "related": [],
    },
    {
        "id": "loops",
        "order": 70,
        "category": "basics",
        "title": "迴圈與流程跳轉",
        "en": "for / while / break / continue",
        "keywords": [r"(?<![A-Za-z])(for|while)\s*\(", r"迴圈", r"(?<![A-Za-z])(break|continue)(?![A-Za-z])"],
        "oneLiner": "次數已知用 for、條件控制用 while、至少做一次用 do-while；break 離開、continue 跳過本輪。",
        "plain": "for 像跑操場固定 10 圈；while 像「還沒吃飽就繼續吃」；break 是直接離場，continue 是跳過這一口、繼續下一口。",
        "pro": [
            "`for (初始化; 條件; 更新)`：三段都可省略，`for(;;)` 是無窮迴圈。",
            "加強型 for `for (String s : list)` 適合走訪陣列或集合，但拿不到索引、也不能在走訪時刪除集合元素（會丟 `ConcurrentModificationException`）。",
            "帶標籤的 `break outer;` 可以一次跳出多層巢狀迴圈；`continue outer;` 跳到外層的下一輪。",
        ],
        "codeTitle": "LoopDemo.java",
        "code": r"""public class LoopDemo {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 1; i <= 10; i++) {          //# 次數已知時首選 for
            if (i % 2 == 0) continue;            //# continue：跳過本輪剩下的程式，直接 i++
            total += i;
        }
        System.out.println("1~10 奇數和 = " + total);

        outer:                                   //# 標籤放在外層迴圈前
        for (int row = 1; row <= 3; row++) {
            for (int col = 1; col <= 3; col++) {
                if (row * col == 4) break outer; //# 帶標籤的 break：一次跳出兩層
                System.out.print(row * col + " ");
            }
        }
        System.out.println();

        int n = 0;
        do {                                     //# do-while 至少執行一次
            n++;
        } while (n < 0);
        System.out.println("n = " + n);
    }
}""",
        "pitfalls": ["while 迴圈忘了更新條件變數 → 無窮迴圈。", "`for (int i = 0; i <= arr.length; i++)` 多跑一次 → `ArrayIndexOutOfBoundsException`。"],
        "exam": ["追蹤巢狀迴圈＋標籤 break/continue 的輸出是經典題型，建議用紙筆列出每輪變數值。"],
        "quiz": [
            {"q": "`break outer;` 的作用？", "options": ["結束整個程式", "跳出標籤 outer 所標示的那層迴圈", "跳回 outer 重新開始", "編譯錯誤"], "answer": 1, "explain": "帶標籤的 break 會結束被標籤標示的那一層（通常是外層）迴圈。"},
            {"q": "do-while 與 while 最大的差別？", "options": ["do-while 至少執行一次", "while 至少執行一次", "do-while 不能用 break", "沒有差別"], "answer": 0, "explain": "do-while 先執行再判斷條件。"},
        ],
        "mind": ["for 次數已知", "while 條件控制", "break / continue", "標籤跳出多層"],
        "terms": [("Label", "標籤", "標示迴圈，讓 break/continue 指定目標層")],
        "related": [],
    },
    {
        "id": "string-equals",
        "order": 80,
        "category": "basics",
        "title": "字串比較：== 與 equals",
        "en": "String Equality",
        "keywords": [r"\.equals", r"equalsIgnoreCase", r"字串比較", r"(?i)string\s*pool|字串池", r"「==」"],
        "oneLiner": "`==` 比的是不是同一個物件（位址），`equals()` 比的是內容；比字串內容一律用 equals。",
        "plain": "`==` 問的是「你們是不是同一個人」，`equals` 問的是「你們長得一不一樣」。雙胞胎長得一樣（equals 為 true），但不是同一個人（== 為 false）。",
        "pro": [
            "字串字面值放在**字串池**（String Pool），內容相同會共用同一個物件，所以 `\"Java\" == \"Java\"` 為 true。",
            "`new String(\"Java\")` 一定在 Heap 建立新物件，和池中的字面值 `==` 為 false。",
            "String 是**不可變**（immutable）：`s.toUpperCase()` 會回傳新字串，原本的 s 不變。",
            "常數放前面 `\"Y\".equals(input)`，input 為 null 也不會 `NullPointerException`。",
        ],
        "codeTitle": "StringEqualsDemo.java",
        "code": r"""public class StringEqualsDemo {
    public static void main(String[] args) {
        String a = "Java";                       //# 字面值放在字串池，相同內容共用同一物件
        String b = "Java";
        String c = new String("Java");           //# new 一定在 Heap 建立新物件
        System.out.println(a == b);              //# true：同一個池物件
        System.out.println(a == c);              //# false：== 比的是參照（位址）
        System.out.println(a.equals(c));         //# true：equals 比的是內容
        System.out.println("y".equalsIgnoreCase("Y"));   //# 忽略大小寫，適合判斷 Y/N 輸入
        String input = null;
        System.out.println("Y".equals(input));   //# 常數放前面：input 為 null 也安全
    }
}""",
        "pitfalls": ["用 `==` 判斷使用者輸入（例如 `answer == \"Y\"`）→ 幾乎永遠是 false。", "呼叫 `s.trim()` 卻沒有接收回傳值，以為 s 已經被修改。"],
        "exam": ["String Pool、`intern()`、不可變性與 `==`／`equals` 的組合題非常常見。", "`StringBuilder` 是可變的，且沒有覆寫 `equals`（比較的是位址）。"],
        "quiz": [
            {"q": "`String a = \"Java\"; String c = new String(\"Java\");` 則 `a == c` 與 `a.equals(c)` 分別為？", "options": ["true / true", "false / true", "true / false", "false / false"], "answer": 1,
             "explain": "new 建立新物件所以位址不同；內容相同所以 equals 為 true。"},
        ],
        "mind": ["== 比位址", "equals 比內容", "字串池共用", "String 不可變"],
        "terms": [("String Pool", "字串池", "JVM 中存放字串字面值的共用區"), ("Immutable", "不可變", "物件建立後內容不能被修改")],
        "related": [],
    },
    # ------------------------------------------------------------------ oop
    {
        "id": "class-object",
        "order": 100,
        "category": "oop",
        "title": "類別與物件：物件導向的起點",
        "en": "Class & Object",
        "keywords": [r"物件導向", r"\bOOP\b", r"(?i)\bobject\b", r"物件", r"(?i)\battribute\b", r"屬性", r"靜態\s*class", r"資料表"],
        "oneLiner": "類別是設計圖（定義欄位與方法），物件是依設計圖 new 出來的實體，每個物件各自擁有一份欄位值。",
        "plain": "類別就像 Excel 的表頭（姓名、國文、英文）或資料庫資料表的欄位設計；物件就是表中的每一列資料。表頭只要設計一次，就能新增無數筆資料 —— 這正是講義用「資料庫」來比喻物件導向的原因。",
        "pro": [
            "**類別（class）**＝ 欄位（field／attribute，描述資料）＋ 方法（method，描述行為）＋ 建構子（constructor，描述如何誕生）。",
            "**物件（object／instance）**由 `new` 在 Heap 建立；同一類別的多個物件各自擁有獨立的欄位值，但共用同一份方法程式碼。",
            "講義中的「靜態 class」指只定義資料結構、沒有 main 的類別；「動態 class」指有 main、可以執行並 new 出物件的類別。專業術語上 `static` 另有意義（屬於類別而非物件），閱讀英文文件時要分清楚。",
            "物件導向四大特性：**封裝**、**繼承**、**多型**、**抽象**；本單元先打好「封裝」與「類別設計」的基礎。",
        ],
        "codeTitle": "StudentApp.java",
        "code": r"""class Student {                                  //# 類別 = 資料表的欄位設計圖，本身沒有 main
    String name;                                 //# 欄位（field）= 屬性（attribute）
    int chi;
    int eng;

    int total() {                                //# 方法 = 物件會做的事（行為）
        return chi + eng;
    }
}

public class StudentApp {                        //# 有 main 的類別才能執行
    public static void main(String[] args) {
        Student s1 = new Student();              //# new = 依設計圖新增一筆資料（物件）
        s1.name = "Allen";
        s1.chi = 60;
        s1.eng = 60;
        Student s2 = new Student();              //# 每個物件各自擁有一份欄位值
        s2.name = "John";
        s2.chi = 70;
        s2.eng = 70;
        System.out.println(s1.name + " 總分 " + s1.total());
        System.out.println(s2.name + " 總分 " + s2.total());
    }
}""",
        "pitfalls": ["只宣告 `Student s1;` 沒有 `new` 就使用 → 區域變數未初始化（編譯錯誤）；若是欄位則為 null → `NullPointerException`。", "把類別名稱小寫開頭（`student`）：可以編譯但違反命名慣例，閱讀性差。"],
        "exam": ["Using Object-Oriented Concepts：類別結構、物件生命週期、`record` 與 `enum`（Java 21 必考）都建立在這個基礎上。"],
        "quiz": [
            {"q": "以資料庫比喻，類別（class）最像？", "options": ["一筆資料", "資料表的欄位設計（結構）", "資料庫伺服器", "SQL 查詢"], "answer": 1, "explain": "class 定義欄位與型別（結構），new 出來的每個物件才是一筆資料。"},
            {"q": "下列何者正確描述物件？", "options": ["類別與物件是同一件事", "物件是依類別建立的實體，各自擁有欄位值", "一個類別只能建立一個物件", "物件不能有方法"], "answer": 1, "explain": "同一類別可以建立任意多個物件，彼此的欄位值互不影響。"},
        ],
        "mind": ["類別 = 設計圖", "物件 = 實體資料", "欄位 + 方法 + 建構子", "資料表比喻"],
        "terms": [("Class", "類別", "定義欄位、建構子與方法的藍圖"), ("Instance", "實例／物件", "依類別在記憶體中建立的實體"), ("Field", "欄位", "類別中描述資料的變數，又稱屬性")],
        "related": ["new-memory"],
    },
    {
        "id": "new-memory",
        "order": 110,
        "category": "oop",
        "title": "new 的執行過程：Stack 與 Heap",
        "en": "Object Creation & Memory",
        "keywords": [r"(?<![A-Za-z])new(?![A-Za-z])", r"(?i)\bstack\b", r"(?i)\bheap\b", r"初始值|預設值", r"實體化|實例化"],
        "oneLiner": "參照變數放在 Stack（存位址），物件本體放在 Heap；欄位有預設值 0／0.0／false／null，區域變數沒有。",
        "plain": "Stack 像寄物處的號碼牌，Heap 像倉庫。`new` 會在倉庫找空位放一箱貨（物件），再把號碼牌（位址）交給你。兩張號碼牌可以指向同一箱貨 —— 所以透過其中一張改內容，另一張也看得到。",
        "pro": [
            "`Student s1 = new Student();` 分兩部分：左邊 `Student s1` 是**宣告參照變數**；右邊 `new Student()` 才是**建立物件（實體化）**。",
            "new 的步驟：① Heap 配置空間 → ② 欄位填預設值（整數 0、浮點 0.0、boolean false、char `\\u0000`、參照 null）→ ③ 執行欄位初始值與初始化區塊 → ④ 執行建構子 → ⑤ 回傳位址給變數。",
            "**區域變數沒有預設值**：使用前沒指定會編譯錯誤。",
            "`=` 左右的型別必須相同或有關係（同類別、父類別或實作的介面），這就是之後「多型」的基礎。",
            "沒有任何參照指向的物件會成為**垃圾回收（GC）**候選，Java 不需要手動釋放記憶體。",
        ],
        "flow": ["宣告參照變數（Stack）", "new 在 Heap 配置空間", "欄位填入預設值", "執行建構子", "位址指定給變數"],
        "codeTitle": "MemoryDemo.java",
        "code": r"""class Box {
    int size;                                    //# 欄位預設值：int → 0
    double price;                                //# double → 0.0
    boolean sold;                                //# boolean → false
    String label;                                //# 參照型別 → null（不是空字串）
}

public class MemoryDemo {
    public static void main(String[] args) {
        Box b1 = new Box();                      //# b1（參照）在 Stack；Box 物件在 Heap
        Box b2 = b1;                             //# 只複製位址：兩個變數指向同一個物件
        b2.size = 10;
        System.out.println(b1.size);             //# 10：透過 b2 改，b1 也看得到
        System.out.println(b1.price + " " + b1.sold + " " + b1.label);
        b1 = null;
        b2 = null;                               //# 已無參照 → 成為 GC 回收候選
    }
}""",
        "pitfalls": ["以為 `b2 = b1` 會複製一份新物件 —— 其實只複製位址。", "以為 String 欄位預設是 `\"\"` —— 其實是 null，呼叫 `label.length()` 會 `NullPointerException`。"],
        "exam": ["「物件何時可被 GC」是常見題：數一數還有幾個參照指向它。", "欄位預設值 vs 區域變數必須初始化，常和 `var` 一起出題。"],
        "quiz": [
            {"q": "類別欄位 `String label;` 未初始化時的值？", "options": ["\"\"（空字串）", "null", "\"null\"", "編譯錯誤"], "answer": 1, "explain": "參照型別欄位的預設值是 null。"},
            {"q": "`Box b2 = b1;` 之後執行 `b2.size = 10;`，`b1.size` 為？", "options": ["0", "10", "編譯錯誤", "不一定"], "answer": 1, "explain": "b2 = b1 只複製位址，兩者指向同一個 Heap 物件。"},
        ],
        "mind": ["Stack 放參照", "Heap 放物件", "預設值 0/0.0/false/null", "無參照 → GC"],
        "terms": [("Stack", "堆疊", "存放方法呼叫框架與區域變數"), ("Heap", "堆積", "存放 new 出來的物件"), ("GC", "垃圾回收", "自動回收不再被參照的物件")],
        "related": ["constructor"],
    },
    {
        "id": "constructor",
        "order": 120,
        "category": "oop",
        "title": "建構子（Constructor）",
        "en": "Constructors",
        "keywords": [r"(?i)constructors?", r"建構式|建構子|建構方法"],
        "oneLiner": "建構子是 new 的最後一步：名稱與類別相同、沒有回傳型別，負責讓物件一誕生就處於正確狀態。",
        "plain": "建構子像新生兒的出生登記：每個物件誕生（new）時一定要辦一次，而且可以有不同的登記方式（多載）—— 例如只登記名字，或連同身高體重一起登記。",
        "pro": [
            "語法：`類別名([參數]) { 初始化步驟 }`，**沒有回傳型別**（連 void 都不寫；寫了 void 就變成一般方法）。",
            "如果類別裡**完全沒寫**建構子，編譯器會自動補一個無參數的**預設建構子**；只要自己寫了任何一個，預設的就不會再出現。",
            "`this(...)` 呼叫同類別的另一個建構子，避免重複程式碼；在 Java 21 中它必須是建構子的**第一個敘述**，且不能和 `super(...)` 同時出現。",
            "建構子適合放「物件誕生時就該算好」的邏輯，例如訂單一建立就計算總價。",
        ],
        "codeTitle": "ConstructorDemo.java",
        "code": r"""class Order {
    private String name;
    private int ruler;
    private int pen;
    private int sum;

    Order(String name) {                         //# 多載建構子：只給名字
        this(name, 0, 0);                        //# this(...) 呼叫另一個建構子，必須是第一行
    }

    Order(String name, int ruler, int pen) {     //# 名稱與類別相同、沒有回傳型別
        this.name = name;                        //# this.name 是欄位；右邊 name 是參數
        this.ruler = ruler;
        this.pen = pen;
        this.sum = ruler * 29 + pen * 30;        //# 物件誕生時就算好總價
    }

    void show() {
        System.out.println(name + " 尺:" + ruler + " 筆:" + pen + " 總價:" + sum);
    }
}

public class ConstructorDemo {
    public static void main(String[] args) {
        new Order("Allen", 2, 1).show();          //# new 的最後一步：執行參數相符的建構子
        new Order("John").show();
    }
}""",
        "pitfalls": ["寫成 `void Order(...)` → 變成普通方法，new 時不會被呼叫。", "自訂了有參數建構子後，再呼叫 `new Order()` → 編譯錯誤（預設建構子已消失）。"],
        "exam": ["預設建構子何時存在、`this()`／`super()` 呼叫鏈與初始化順序是 OOP 必考題。", "`record` 會自動產生標準建構子，也可以寫精簡建構子（compact constructor）做驗證。"],
        "quiz": [
            {"q": "若類別中只自訂了 `Order(String name)`，執行 `new Order()` 會？", "options": ["自動呼叫預設建構子", "編譯錯誤：已無無參數建構子", "建立 name 為 null 的物件", "執行期例外"], "answer": 1,
             "explain": "只有在完全沒寫任何建構子時，編譯器才會自動補上預設建構子。"},
            {"q": "關於 `this(...)`，何者正確（Java 21）？", "options": ["可以寫在建構子任何位置", "必須是建構子的第一個敘述", "可以在一般方法中使用", "可以和 super(...) 同時出現"], "answer": 1,
             "explain": "this(...) 與 super(...) 都必須是建構子的第一個敘述，因此兩者只能擇一。"},
        ],
        "mind": ["名稱 = 類別名", "沒有回傳型別", "預設建構子規則", "this(...) 第一行"],
        "terms": [("Constructor", "建構子／建構式", "建立物件時自動執行的初始化程式"), ("Default Constructor", "預設建構子", "完全沒寫建構子時編譯器自動提供的無參數版本")],
        "related": ["this-scope", "overload"],
    },
    {
        "id": "overload",
        "order": 130,
        "category": "oop",
        "title": "多載（Overloading）",
        "en": "Method Overloading",
        "keywords": [r"(?i)overload", r"多載"],
        "oneLiner": "同名方法只要參數的個數、型別或順序不同就能共存；呼叫哪一個在編譯期就決定。",
        "plain": "多載像同一間店的「A 套餐」：可以選不同飲料（參數型別不同）或加點（參數個數不同）。你點餐時給了什麼，店員就做對應的那一份 —— 使用時只會選中一種（單選）。",
        "pro": [
            "**方法簽章** ＝ 方法名稱 ＋ 參數型別清單；回傳型別、參數名稱、存取修飾字都不是簽章的一部分。",
            "只有回傳型別不同 → **不算多載**，編譯錯誤。",
            "多載解析順序：**完全符合 → 基本型別放寬（widening）→ 自動裝箱（boxing）→ 可變參數（varargs）**。",
            "建構子也能多載，搭配 `this(...)` 讓簡短版建構子委派給完整版。",
        ],
        "codeTitle": "OverloadDemo.java",
        "code": r"""public class OverloadDemo {
    static int add(int a, int b) {               //# 簽章 = 方法名稱 + 參數型別清單
        return a + b;
    }
    static double add(double a, double b) {      //# 參數型別不同 → 合法多載
        return a + b;
    }
    static int add(int a, int b, int c) {        //# 參數個數不同 → 合法多載
        return a + b + c;
    }
    // static long add(int a, int b) { ... }     ← 編譯錯誤：只有回傳型別不同
    static void show(long x)    { System.out.println("long " + x); }
    static void show(Integer x) { System.out.println("Integer " + x); }

    public static void main(String[] args) {
        System.out.println(add(1, 2));           //# 編譯期決定：int 版本
        System.out.println(add(1.5, 2));         //# 2 放寬成 2.0 → double 版本
        System.out.println(add(1, 2, 3));
        show(5);                                 //# 放寬優先於裝箱：印出 long 5
    }
}""",
        "pitfalls": ["以為改回傳型別就能多載。", "把多載（overload，同一類別、參數不同）和覆寫（override，子類別、簽章相同）搞混。"],
        "exam": ["給一組多載方法加上呼叫敘述，問「印出什麼」或「哪一行編譯錯誤」—— 背熟 widening → boxing → varargs 的優先順序。"],
        "quiz": [
            {"q": "下列何者「不是」合法的多載？", "options": ["參數個數不同", "參數型別不同", "參數型別順序不同", "只有回傳型別不同"], "answer": 3, "explain": "回傳型別不屬於方法簽章。"},
            {"q": "有 show(long) 與 show(Integer) 兩個版本，呼叫 show(5) 會執行？", "options": ["show(long)", "show(Integer)", "編譯錯誤：模稜兩可", "執行期才決定"], "answer": 0,
             "explain": "int → long 的放寬轉型優先於 int → Integer 的裝箱。"},
        ],
        "mind": ["同名不同參數", "回傳型別不算", "放寬 → 裝箱 → varargs", "建構子也能多載"],
        "terms": [("Overloading", "多載", "同一類別中同名但參數不同的方法"), ("Signature", "方法簽章", "方法名稱加參數型別清單")],
        "related": ["constructor"],
    },
    {
        "id": "this-scope",
        "order": 140,
        "category": "oop",
        "title": "this 與變數生命週期",
        "en": "this & Variable Scope",
        "keywords": [r"(?<![A-Za-z])this(?![A-Za-z])", r"生命週期", r"(?i)\blocal\b", r"區域變數|全域|全區"],
        "oneLiner": "區域變數隨方法結束消失；欄位跟著物件活；static 欄位全類別共用一份。this 指的是「目前這個物件」。",
        "plain": "this 就是物件在說「我自己的」。當參數和欄位都叫 count，`this.count` 是「我口袋裡的 count」，單寫 `count` 是「剛拿到手上的 count」（參數）。",
        "pro": [
            "**區域變數（Local）**：宣告在方法或區塊內，存在 Stack frame，方法結束就消失，必須先初始化。",
            "**實例變數（物件類變數）**：宣告在類別內、方法外，每個物件一份，用 `this.欄位` 存取，物件被回收才消失。",
            "**類別變數（static）**：整個類別共用一份，講義所說的「Global／全區」最接近這個概念（Java 沒有真正的全域變數）。",
            "參數名稱與欄位相同時，參數會**遮蔽**（shadow）欄位，必須寫 `this.欄位`；`static` 方法中沒有 `this`。",
            "`return this;` 可以讓方法串接呼叫（fluent API），例如 `sb.append(\"a\").append(\"b\")`。",
        ],
        "codeTitle": "Counter.java",
        "code": r"""public class Counter {
    private int count;                           //# 實例變數：跟著物件活
    private static int created;                  //# static 欄位：整個類別共用一份

    Counter(int count) {
        this.count = count;                      //# 參數遮蔽了欄位，用 this.count 指名物件的 count
        created++;
    }

    void add(int step) {
        int before = count;                      //# 區域變數：方法結束就消失
        count += step;
        System.out.println(before + " → " + count);
    }

    Counter next() {
        count++;
        return this;                             //# 回傳自己 → 可以串接 c.next().next()
    }

    public static void main(String[] args) {
        Counter c = new Counter(10);
        c.add(5);
        c.next().next();
        System.out.println("count = " + c.count + "，已建立 " + created + " 個物件");
    }
}""",
        "pitfalls": ["建構子寫 `count = count;` → 只是把參數指定給自己，欄位仍是 0。", "在 `static void main` 裡寫 `this.count` → 編譯錯誤。"],
        "exam": ["變數可視範圍（scope）題：區塊內宣告的變數在區塊外不能用；同名區域變數不能在巢狀區塊重複宣告。"],
        "quiz": [
            {"q": "在 static 方法中使用 this 會？", "options": ["指向第一個建立的物件", "編譯錯誤", "回傳 null", "指向類別本身"], "answer": 1, "explain": "static 方法屬於類別，呼叫時不一定有物件，所以沒有 this。"},
            {"q": "方法內宣告的區域變數，生命週期為？", "options": ["整個程式執行期間", "物件存在期間", "該方法（或區塊）執行期間", "直到 GC 執行"], "answer": 2, "explain": "區域變數存在 Stack frame，方法結束就消失。"},
        ],
        "mind": ["區域變數：方法內", "實例變數：this.欄位", "static：類別共用", "參數遮蔽欄位"],
        "terms": [("Shadowing", "遮蔽", "內層同名變數蓋住外層變數"), ("Scope", "可視範圍", "變數可以被存取的程式區域")],
        "related": ["encapsulation"],
    },
    {
        "id": "methods",
        "order": 150,
        "category": "oop",
        "title": "自訂方法：void 與 return",
        "en": "Defining Methods",
        "keywords": [r"(?i)\bmethods?\b", r"方法", r"函式", r"(?<![A-Za-z])void(?![A-Za-z])", r"(?<![A-Za-z])return(?![A-Za-z])"],
        "oneLiner": "方法 = 封裝好的功能：`void` 只做事不回傳，其他型別必須用 return 交回一個值；Java 一律傳值。",
        "plain": "方法像自動販賣機：投入參數（硬幣與選擇）、執行步驟、吐出回傳值（飲料）。`void` 方法則像「退幣鈕」—— 按下去會做事，但不會給你商品。",
        "pro": [
            "語法：`回傳型別 方法名稱([參數]) { 程式步驟 }`；依「有無參數 × 有無回傳」可分四種組合。",
            "宣告了非 void 的回傳型別，**每一條執行路徑**都必須 `return` 該型別的值（或丟出例外），否則編譯錯誤。",
            "Java 一律 **pass by value**：基本型別傳「值的複本」；參照型別傳「位址的複本」—— 方法內可以改到同一個物件的內容，但無法讓外面的變數指向別的物件。",
            "好方法的原則：名稱用動詞開頭（`calculate`、`getTotal`）、一個方法只做一件事、重複的計算抽成方法（例如訂單的 `calculate()`）。",
        ],
        "codeTitle": "MethodDemo.java",
        "code": r"""public class MethodDemo {
    static void greet() {                        //# 無參數、無回傳（void）
        System.out.println("歡迎光臨");
    }
    static void printTotal(int price, int qty) { //# 有參數、無回傳
        System.out.println("小計：" + price * qty);
    }
    static int discount(int amount, int rate) {  //# 有參數、有回傳：必須 return 一個 int
        int d = amount * rate / 100;
        return Math.min(d, 3000);                //# return 立刻結束方法並交回值
    }
    static int lucky() {                         //# 無參數、有回傳
        return 7;
    }
    static void tryChange(int x, int[] arr) {
        x = 99;                                  //# 基本型別傳值的複本：外面不受影響
        arr[0] = 99;                             //# 參照型別傳位址的複本：改到同一個陣列
    }

    public static void main(String[] args) {
        greet();
        printTotal(120, 3);
        System.out.println("折扣：" + discount(50000, 10));
        int n = 1;
        int[] data = {1};
        tryChange(n, data);
        System.out.println(n + " / " + data[0] + " / " + lucky());   //# 印出 1 / 99 / 7
    }
}""",
        "pitfalls": ["非 void 方法在 if 分支中 return，但 else 路徑沒有 return → 編譯錯誤 missing return statement。", "呼叫有回傳值的方法卻沒有接收結果（例如 `s.trim();`），以為資料已被修改。"],
        "exam": ["pass by value 的追蹤題（修改參數 vs 修改物件內容）幾乎每份考卷都有。", "`return` 後面的敘述是 unreachable code → 編譯錯誤。"],
        "quiz": [
            {"q": "宣告為 `static int discount(int a)` 的方法，下列何者必須成立？", "options": ["方法內可以不寫 return", "每條執行路徑都必須 return 一個 int（或丟出例外）", "只能回傳 0 或 1", "不能有參數"], "answer": 1, "explain": "編譯器會檢查所有可能的執行路徑都有回傳值。"},
            {"q": "呼叫 tryChange(n, data) 後，基本型別 n 與陣列元素 data[0] 的變化？", "options": ["兩者都變", "兩者都不變", "n 不變、data[0] 改變", "n 改變、data[0] 不變"], "answer": 2,
             "explain": "Java 一律傳值：基本型別傳值的複本；參照型別傳位址的複本，所以能改到同一個陣列。"},
        ],
        "mind": ["void：只做事", "return：交回值", "四種參數／回傳組合", "Java 一律傳值"],
        "terms": [("Return Type", "回傳型別", "方法執行完交回的資料型別"), ("Pass by Value", "傳值呼叫", "傳入的是值或位址的複本")],
        "related": ["encapsulation"],
    },
    {
        "id": "encapsulation",
        "order": 160,
        "category": "oop",
        "title": "封裝：private ＋ getter／setter",
        "en": "Encapsulation",
        "keywords": [r"封裝", r"(?i)encapsulation", r"(?i)getter|setter", r"(?<![A-Za-z])private(?![A-Za-z])"],
        "oneLiner": "欄位加 private 藏起來，只開放有驗證的方法存取，確保物件永遠處於合法狀態。",
        "plain": "封裝像 ATM：你不能打開機器直接拿錢（private 欄位），只能透過按鈕（方法）操作，而機器會先驗證密碼和餘額（入口驗證）。",
        "pro": [
            "步驟：① 欄位加 `private` → ② 設計讀取方法 **getter**（`型別 getXxx()`）→ ③ 設計修改方法 **setter**（`void setXxx(參數)`）並在裡面驗證。",
            "`boolean` 欄位的 getter 慣例命名為 `isXxx()`。",
            "不是每個欄位都需要 setter：只讀資料只給 getter；更好的做法是用有意義的方法（`deposit`、`changeQuantity`）取代裸 setter。",
            "存取修飾字範圍：`private`（同類別）＜ 預設（同套件）＜ `protected`（同套件＋子類別）＜ `public`（全部）。",
            "Java 16+ 的 `record` 是不可變的資料載體，自動產生 private final 欄位與存取方法，是「封裝」的現代寫法。",
        ],
        "uml": {"name": "Account", "fields": ["- balance : int"], "ctors": [], "methods": ["+ getBalance() : int", "+ deposit(amount : int) : void", "+ withdraw(amount : int) : boolean"]},
        "codeTitle": "EncapsulationDemo.java",
        "code": r"""class Account {
    private int balance;                         //# 1. 欄位加 private：外部不能直接改

    public int getBalance() {                    //# 2. getter：唯讀開放
        return balance;
    }

    public void deposit(int amount) {            //# 3. 以有意義的方法取代裸 setter
        if (amount <= 0) {
            throw new IllegalArgumentException("金額必須大於 0");   //# 在入口驗證，保證狀態合法
        }
        balance += amount;
    }

    public boolean withdraw(int amount) {
        if (amount <= 0 || amount > balance) return false;
        balance -= amount;
        return true;
    }
}

public class EncapsulationDemo {
    public static void main(String[] args) {
        Account a = new Account();
        a.deposit(1000);
        System.out.println(a.withdraw(300));     //# true
        System.out.println(a.withdraw(5000));    //# false：規則封裝在類別裡
        System.out.println("餘額 " + a.getBalance());
    }
}""",
        "pitfalls": ["setter 沒做任何驗證，等於把 private 白寫了。", "getter 直接回傳內部可變物件（例如 List）→ 外部仍可修改內容；應回傳複本或不可變視圖。"],
        "exam": ["存取修飾字可視範圍表（同類別／同套件／子類別／其他）必背。", "`record` 的欄位是 private final、沒有 setter，是 Java 21 熱門考點。"],
        "quiz": [
            {"q": "封裝的主要目的？", "options": ["讓程式跑更快", "隱藏內部資料，只透過方法存取並在入口驗證", "減少類別數量", "讓欄位可以被任何人修改"], "answer": 1, "explain": "封裝保護物件的內部狀態，由類別自己維護規則。"},
            {"q": "private 欄位可以在哪裡直接存取？", "options": ["同一個套件的任何類別", "子類別", "只有宣告它的類別內部", "任何地方"], "answer": 2, "explain": "private 的可視範圍只限宣告它的類別。"},
        ],
        "mind": ["欄位 private", "getter 讀取", "setter 驗證", "有意義的方法名稱"],
        "terms": [("Encapsulation", "封裝", "隱藏資料、只透過方法存取"), ("Getter / Setter", "存取方法", "讀取／修改私有欄位的公開方法")],
        "related": ["uml"],
    },
    {
        "id": "uml",
        "order": 170,
        "category": "oop",
        "title": "UML 類別圖：Field／Constructor／Method",
        "en": "UML Class Diagram",
        "keywords": [r"\bUML\b", r"塑模", r"(?i)class\s+structure"],
        "oneLiner": "UML 類別圖分三格：類別名稱、欄位、方法（含建構子）；+ public、- private、# protected、~ 套件。",
        "plain": "UML 類別圖是程式的建築藍圖：先畫出每個房間（類別）有哪些家具（欄位）和功能（方法），團隊看圖就能溝通，不必先讀完所有程式碼。",
        "pro": [
            "三格結構：**類別名稱** → **屬性（Fields）** → **操作（Constructors、Methods）**。",
            "寫法：`可視性 名稱 : 型別`，例如 `- price : int`；方法寫 `+ getPrice() : int`。",
            "可視性符號：`+` public、`-` private、`#` protected、`~` package（預設）；底線表示 static。",
            "類別之間的關係：繼承（空心三角箭頭）、實作（虛線空心三角）、關聯／聚合／組合（菱形）。",
        ],
        "uml": {"name": "Product", "fields": ["- name : String", "- price : int"], "ctors": ["+ Product(name : String, price : int)"], "methods": ["+ getName() : String", "+ getPrice() : int", "+ setPrice(price : int) : void"]},
        "codeTitle": "Product.java",
        "code": r"""public class Product {                           //# UML 第 1 格：類別名稱
    private String name;                         //# UML 第 2 格：- name : String
    private int price;                           //# - price : int

    public Product(String name, int price) {     //# UML 第 3 格：+ Product(name : String, price : int)
        this.name = name;
        this.price = price;
    }

    public String getName() { return name; }     //# + getName() : String
    public int getPrice() { return price; }      //# + getPrice() : int
    public void setPrice(int price) {            //# + setPrice(price : int) : void
        if (price >= 0) this.price = price;
    }
}""",
        "pitfalls": ["把型別寫在名稱前面（`int price`）—— UML 慣例是 `price : int`。", "忘了標可視性符號，看不出封裝設計。"],
        "exam": ["1Z0-830 不直接考 UML，但題目常用類別圖描述繼承關係，要能讀懂。"],
        "quiz": [
            {"q": "UML 類別圖中 `- price : int` 的 `-` 代表？", "options": ["public", "private", "protected", "static"], "answer": 1, "explain": "- 表示 private。"},
            {"q": "UML 類別圖三格由上而下依序是？", "options": ["方法、欄位、類別名", "類別名、欄位、方法（含建構子）", "欄位、類別名、方法", "類別名、方法、欄位"], "answer": 1, "explain": "名稱 → 屬性 → 操作。"},
        ],
        "mind": ["三格：名稱/欄位/方法", "+ - # ~ 可視性", "名稱 : 型別", "類別關係箭頭"],
        "terms": [("UML", "統一塑模語言", "Unified Modeling Language，軟體設計的標準圖示語言")],
        "related": ["encapsulation"],
    },
    # ------------------------------------------------------------------ api
    {
        "id": "java-api-import",
        "order": 180,
        "category": "api",
        "title": "Java API 文件、套件與 import",
        "en": "Java API & Packages",
        "keywords": [r"\bAPI\b", r"(?<![A-Za-z])import(?![A-Za-z])", r"java\.(lang|util|io|sql)", r"函式庫", r"(?i)\bpackage\b", r"套件"],
        "oneLiner": "java.lang 自動匯入；其他套件用 import 取簡稱。import 不會載入程式，只是省略完整名稱。",
        "plain": "Java API 是一座巨大的圖書館：java.lang 是放在櫃檯的常用書（免借書證直接用）；其他套件要先 import（辦借書證），才能直接喊書名。",
        "pro": [
            "必考常用套件：`java.lang`（String、Math、包裝類別，自動匯入）、`java.util`（集合、Scanner）、`java.io`／`java.nio.file`（輸入輸出）、`java.time`（日期時間）、`java.sql`（資料庫）。",
            "`import java.util.*;` 只匯入該套件的類別，**不包含子套件**；同名類別（如 `java.util.Date` 與 `java.sql.Date`）同時萬用匯入、又直接使用簡稱 → 編譯錯誤。",
            "import 只是編譯期的「簡稱對照表」，不影響執行效能；也可以不 import、直接寫完整名稱（FQCN）。",
            "查 API 文件的重點：方法簽章（參數、回傳型別）、`@since` 版本、會丟出哪些例外、是否 `static`。Java 21 API：https://docs.oracle.com/en/java/javase/21/docs/api/",
        ],
        "codeTitle": "ApiDemo.java",
        "code": r"""import java.util.ArrayList;                      //# 單一類別匯入：清楚知道用了誰
import java.util.List;
import java.time.*;                              //# 萬用字元：不含子套件 java.time.format

public class ApiDemo {
    public static void main(String[] args) {
        String s = "  hello api  ";             //# String、Math 在 java.lang，免 import
        System.out.println(s.strip().toUpperCase());     //# 查 API：strip() 是 Java 11 新增
        System.out.println(Math.max(3, 7));
        List<String> names = new ArrayList<>();          //# 介面型別宣告、實作類別建立
        names.add("Allen");
        names.add("John");
        System.out.println(names + " 今天 " + LocalDate.now());
        java.sql.Date sqlDate = java.sql.Date.valueOf("2026-12-22");   //# 不 import 也能用完整名稱（FQCN）
        System.out.println(sqlDate);
    }
}""",
        "pitfalls": ["以為 `import java.*;` 可以匯入全部 → 編譯錯誤，java 底下沒有類別。", "import 寫在 class 宣告之後 → 編譯錯誤。"],
        "exam": ["import 衝突與萬用字元範圍是經典題；`import static` 用來匯入靜態成員（如 `Math.PI`）。"],
        "quiz": [
            {"q": "哪個套件不需要 import 就能使用？", "options": ["java.util", "java.io", "java.lang", "java.sql"], "answer": 2, "explain": "java.lang 由編譯器自動匯入。"},
            {"q": "`import java.time.*;` 是否會匯入 java.time.format.DateTimeFormatter？", "options": ["會", "不會，萬用字元不包含子套件", "只在 Java 21 會", "會，但要加 static"], "answer": 1, "explain": "子套件是獨立的套件，需要另外 import。"},
        ],
        "mind": ["java.lang 自動匯入", "import 取簡稱", "* 不含子套件", "查 API 看簽章"],
        "terms": [("API", "應用程式介面", "JDK 提供的類別與方法集合"), ("FQCN", "完整類別名稱", "含套件名稱的類別全名，如 java.util.List")],
        "related": ["wrapper-class"],
    },
    {
        "id": "wrapper-class",
        "order": 190,
        "category": "api",
        "title": "包裝類別與自動裝箱",
        "en": "Wrapper Classes & Autoboxing",
        "keywords": [r"(?i)wrapper", r"(?i)boxing", r"包裝類別", r"\bInteger\b", r"parse(Int|Double)"],
        "oneLiner": "每個基本型別都有對應的包裝類別；Autoboxing 自動包裝與拆箱，比內容用 equals，字串轉數字用 parseXxx。",
        "plain": "包裝類別像把裸數字裝進禮盒（物件），才能放進只收「物件」的地方（例如 `List<Integer>`）。Autoboxing 就是店員自動幫你包裝與拆封。",
        "pro": [
            "對應關係：`char`→`Character`、`int`→`Integer`，其他都是首字大寫（`Byte`、`Short`、`Long`、`Float`、`Double`、`Boolean`）。`String` 不是包裝類別。",
            "`new Integer(10)` 自 Java 9 起標示 deprecated（Java 16 起標記將移除）；請用 `Integer.valueOf(10)` 或直接 `Integer y = 10;`（Autoboxing）。",
            "`Integer.valueOf` 會快取 **-128～127**：範圍內 `==` 為 true，範圍外為 false —— 所以包裝物件比較內容請用 `equals`。",
            "轉型工具：`Integer.parseInt(\"25\")` 回傳 `int`；`Integer.valueOf(\"25\")` 回傳 `Integer`；`String.valueOf(25)` 或 `\"\" + 25` 把數字轉回字串。",
            "拆箱 null → `NullPointerException`。",
        ],
        "codeTitle": "WrapperDemo.java",
        "code": r"""public class WrapperDemo {
    public static void main(String[] args) {
        Integer x = 127, y = 127;                //# Autoboxing：底層呼叫 Integer.valueOf
        Integer m = 128, n = 128;
        System.out.println(x == y);              //# true：-128～127 有快取，同一物件
        System.out.println(m == n);              //# false：超出快取範圍，不同物件
        System.out.println(m.equals(n));         //# true：比內容請用 equals
        int total = m + n;                       //# Unboxing：自動拆箱成 int 再相加
        int qty = Integer.parseInt("25");        //# 字串 → int（GUI 的 getText() 最常用）
        double price = Double.parseDouble("20.5");
        System.out.println(total + " " + qty * price);
        System.out.println(Integer.MAX_VALUE + " / " + Integer.toBinaryString(10));
    }
}""",
        "pitfalls": ["用 `==` 比較兩個 Integer 物件 → 128 以上就出錯。", "`Integer.parseInt(\" 25\")` 含空白 → `NumberFormatException`，先 `trim()`。", "`Integer count = null; count++;` → `NullPointerException`。"],
        "exam": ["Autoboxing 與多載解析、Integer 快取、拆箱 NPE 是高頻陷阱題。", "集合只能放物件：`List<int>` 編譯錯誤，要寫 `List<Integer>`。"],
        "quiz": [
            {"q": "`Integer m = 128, n = 128;` 則 `m == n` 為？", "options": ["true", "false", "編譯錯誤", "NullPointerException"], "answer": 1, "explain": "超出 -128～127 快取範圍，是兩個不同物件。"},
            {"q": "`Integer x = null; int y = x;` 會？", "options": ["y = 0", "編譯錯誤", "執行期 NullPointerException", "y = null"], "answer": 2, "explain": "自動拆箱時會呼叫 x.intValue()，x 為 null 所以丟出 NPE。"},
        ],
        "mind": ["int ↔ Integer", "Autoboxing / Unboxing", "快取 -128～127", "parseInt 字串轉數字"],
        "terms": [("Autoboxing", "自動裝箱", "基本型別自動轉成對應的包裝物件"), ("Unboxing", "自動拆箱", "包裝物件自動轉回基本型別")],
        "related": ["string-equals"],
    },
    # ------------------------------------------------------------------ gui
    {
        "id": "windowbuilder",
        "order": 200,
        "category": "gui",
        "title": "WindowBuilder 與 JFrame：Design ↔ Source",
        "en": "Eclipse WindowBuilder",
        "keywords": [r"(?i)window\s*builder", r"\bJFrame\b", r"(?i)\bdesign\b", r"外觀排版", r"(?i)\bproperties\b", r"(?i)\bsource\b", r"(?i)\bform\b"],
        "oneLiner": "WindowBuilder 讓你在 Design 頁籤拖拉排版、在 Properties 設屬性，所有操作都即時產生 Source 頁籤中的 Java 程式碼。",
        "plain": "WindowBuilder 像室內設計軟體：Design 頁籤拖拉家具（元件）擺位置，Source 頁籤就是施工圖（Java 程式碼），兩邊即時同步。你也可以直接改施工圖，畫面會跟著更新。",
        "pro": [
            "建立視窗：**File → New → Other → WindowBuilder → Swing Designer → JFrame**（NetBeans 稱為 JFrame Form）。產生的類別 `extends JFrame`。",
            "編輯器底部有 **Source**／**Design** 兩個頁籤。Design 由左而右：Structure（元件樹＋Properties 屬性面板）、Palette（System、Containers、Layouts、Components…）、設計畫布。",
            "**Properties** 常用屬性：`text`（顯示文字）、`Variable`（變數名稱，建議改成 `txtPrice`、`btnCalc` 等有意義的名稱）、`font`、`bounds`。",
            "WindowBuilder 產生的 `main` 用 `EventQueue.invokeLater(...)` 在 **EDT（事件派送執行緒）**上建立視窗，因為 Swing 元件不是執行緒安全的。",
            "預設 JFrame 按 X 只會**隱藏**視窗；WindowBuilder 範本會幫你加上 `setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE)`。",
        ],
        "flow": ["New → WindowBuilder → JFrame", "Design：拖拉 Containers／Components", "Properties：改 text 與變數名稱", "雙擊按鈕產生事件程式", "Run As → Java Application"],
        "codeTitle": "MainFrame.java",
        "code": r"""import java.awt.EventQueue;
import javax.swing.JFrame;
import javax.swing.JPanel;
import javax.swing.border.EmptyBorder;

public class MainFrame extends JFrame {          //# WindowBuilder 產生的視窗類別：繼承 JFrame
    private JPanel contentPane;                  //# 內容面板：所有元件都放在這個 Container 上

    public static void main(String[] args) {
        EventQueue.invokeLater(() -> {           //# 在 EDT（事件派送執行緒）上建立 Swing 元件
            MainFrame frame = new MainFrame();
            frame.setVisible(true);              //# 視窗預設隱藏，要 setVisible(true) 才會出現
        });
    }

    public MainFrame() {                         //# Design 頁籤的拖拉結果都會轉成建構子裡的程式碼
        setTitle("訂單報價系統");
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);   //# 否則按 X 只隱藏視窗，程式仍在背景執行
        setBounds(100, 100, 450, 300);           //# x, y, 寬, 高（像素）
        contentPane = new JPanel();
        contentPane.setBorder(new EmptyBorder(5, 5, 5, 5));
        setContentPane(contentPane);
        contentPane.setLayout(null);             //# Absolute layout：元件用 setBounds 定位
    }
}""",
        "pitfalls": ["忘了 `setVisible(true)` → 程式執行了但看不到視窗。", "在 Source 頁籤把元件改成區域變數或寫成複雜運算，Design 頁籤可能無法解析（顯示 parse error）。", "變數名稱沿用預設的 `textField_1`、`btnNewButton`，程式一長就看不懂。"],
        "exam": [EXAM_NOTE_GUI, "`EventQueue.invokeLater(() -> ...)` 中的 Lambda 就是 `Runnable` 函式介面的實作 —— 這是考點。"],
        "quiz": [
            {"q": "JFrame 預設按右上角 X 會？", "options": ["結束整個程式", "只隱藏視窗（HIDE_ON_CLOSE），程式仍在執行", "什麼都不做", "最小化視窗"], "answer": 1, "explain": "要加上 setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE) 才會結束程式。"},
            {"q": "在 WindowBuilder 的 Design 頁籤拖拉元件，實際上會？", "options": ["產生二進位設計檔", "自動在 Source 頁籤產生對應的 Java 程式碼", "只存在記憶體中", "產生 XML 版面檔"], "answer": 1, "explain": "WindowBuilder 是雙向工具：畫面與 Java 程式碼即時同步。"},
        ],
        "mind": ["Design ↔ Source 同步", "Palette 拖拉元件", "Properties 設屬性", "EDT：invokeLater", "EXIT_ON_CLOSE"],
        "terms": [("JFrame", "視窗框架", "Swing 的頂層視窗類別"), ("EDT", "事件派送執行緒", "Event Dispatch Thread，負責繪製畫面與處理事件"), ("Palette", "元件面板", "WindowBuilder 中可拖拉的元件清單")],
        "related": ["event-driven"],
    },
    {
        "id": "swing-containers",
        "order": 210,
        "category": "gui",
        "title": "Containers 與版面配置：JPanel／Layout",
        "en": "Containers & Layout Managers",
        "keywords": [r"(?i)\bcontainers?\b", r"\bJPanel\b", r"(?i)\blayout\b", r"版面配置|版面"],
        "oneLiner": "Container 是裝元件的盒子（JFrame 的內容面板、JPanel），Layout Manager 決定盒子裡的元件怎麼排。",
        "plain": "Container 是收納盒，Layout 是收納規則：FlowLayout 像書架由左到右排、BorderLayout 像房子分東西南北中、GridLayout 像蛋盒每格一樣大。盒子裡還能再放盒子（巢狀 JPanel）。",
        "pro": [
            "**JFrame** 是頂層視窗，元件實際上放在它的 **content pane**（預設 `BorderLayout`）；`frame.add(x)` 會自動轉交給 content pane。",
            "**JPanel** 是最常用的中間容器，預設 `FlowLayout`；把相關元件群組在一個 JPanel，再把多個 JPanel 組合起來。",
            "常見 Layout：`FlowLayout`（依序排隊）、`BorderLayout`（五區）、`GridLayout`（等大格子）、`GridBagLayout`（最彈性）、`null`／Absolute（用 `setBounds` 絕對定位）。",
            "Absolute layout 拖拉最直覺，但視窗縮放、字型或 DPI 改變時不會自動調整；正式專案建議用 Layout Manager 或 WindowBuilder 的 `MigLayout`／`GroupLayout`。",
        ],
        "codeTitle": "LayoutDemo.java",
        "code": r"""import java.awt.BorderLayout;
import java.awt.FlowLayout;
import java.awt.GridLayout;
import javax.swing.*;

public class LayoutDemo {
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            JFrame f = new JFrame("版面配置示範");
            f.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);

            JPanel form = new JPanel(new GridLayout(2, 2, 8, 8));   //# GridLayout：等大格子，適合表單
            form.add(new JLabel("單價："));
            form.add(new JTextField(8));
            form.add(new JLabel("數量："));
            form.add(new JTextField(8));

            JPanel buttons = new JPanel(new FlowLayout(FlowLayout.RIGHT));  //# FlowLayout：JPanel 預設版面
            buttons.add(new JButton("計算"));

            f.add(form, BorderLayout.CENTER);    //# content pane 預設 BorderLayout：東西南北中
            f.add(buttons, BorderLayout.SOUTH);  //# 小容器放進大容器（巢狀）
            f.pack();                            //# 依元件偏好大小自動決定視窗尺寸
            f.setLocationRelativeTo(null);       //# 視窗置中
            f.setVisible(true);
        });
    }
}""",
        "pitfalls": ["BorderLayout 同一區放兩個元件 → 後放的蓋掉先放的。", "Absolute layout 在高 DPI 螢幕上文字被截斷。"],
        "exam": [EXAM_NOTE_GUI],
        "quiz": [
            {"q": "JPanel 的預設版面管理員是？", "options": ["BorderLayout", "FlowLayout", "GridLayout", "null（絕對定位）"], "answer": 1, "explain": "JPanel 預設 FlowLayout；JFrame 的 content pane 預設 BorderLayout。"},
            {"q": "JFrame 內容面板（content pane）的預設版面管理員是？", "options": ["BorderLayout", "FlowLayout", "GridLayout", "BoxLayout"], "answer": 0, "explain": "BorderLayout 分為 NORTH、SOUTH、EAST、WEST、CENTER 五區。"},
        ],
        "mind": ["JFrame content pane", "JPanel 群組元件", "Flow / Border / Grid", "Absolute 的取捨"],
        "terms": [("Container", "容器", "可以容納其他元件的元件"), ("Layout Manager", "版面管理員", "決定容器內元件位置與大小的規則")],
        "related": ["swing-controls"],
    },
    {
        "id": "swing-controls",
        "order": 220,
        "category": "gui",
        "title": "Controls：JLabel／JTextField／JTextArea／JButton",
        "en": "Swing Components",
        "keywords": [r"(?i)\bcontrols?\b", r"\bJ(Label|TextField|TextArea|Button)\b", r"控制項"],
        "oneLiner": "JLabel 顯示、JTextField 單行輸入、JTextArea 多行文字、JButton 觸發動作；元件名稱都以 J 開頭。",
        "plain": "控制項就是表單上的各種欄位：JLabel 是說明牌、JTextField 是單行填空格、JTextArea 是多行留言板、JButton 是送出鈕。",
        "pro": [
            "**JLabel**：顯示文字或圖示，使用者不能編輯；常用 `setText()`、`setIcon()`。",
            "**JTextField**：單行輸入，`getText()` 取值、`setText()` 設值；按 Enter 也會觸發 ActionEvent。",
            "**JTextArea**：多行文字，`append()` 接在後面、`setText()` 整個取代；本身沒有捲軸，要放進 `JScrollPane`；輸出用途可 `setEditable(false)`。",
            "**JButton**：使用者點擊時產生 `ActionEvent`，透過 `addActionListener` 接上處理程式。",
            "Swing 元件繼承自 `JComponent`，共用 `setEnabled()`、`setVisible()`、`setFont()`、`setToolTipText()` 等方法。",
        ],
        "codeTitle": "ControlsDemo.java",
        "code": r"""import javax.swing.*;

public class ControlsDemo {
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            JFrame f = new JFrame("控制項示範");
            f.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
            f.setLayout(null);
            f.setSize(360, 260);

            JLabel lbl = new JLabel("姓名：");       //# JLabel：顯示文字，使用者不能編輯
            lbl.setBounds(20, 20, 60, 25);
            JTextField txtName = new JTextField();   //# JTextField：單行輸入
            txtName.setBounds(80, 20, 160, 25);
            JButton btn = new JButton("打招呼");     //# JButton：事件來源（event source）
            btn.setBounds(250, 20, 80, 25);
            JTextArea area = new JTextArea();        //# JTextArea：多行文字
            area.setEditable(false);                 //# 輸出用途設為唯讀
            JScrollPane scroll = new JScrollPane(area);   //# JTextArea 要包進 JScrollPane 才有捲軸
            scroll.setBounds(20, 60, 310, 140);

            btn.addActionListener(e -> area.append("哈囉，" + txtName.getText() + "\n"));   //# append 接在後面；setText 整個取代

            f.add(lbl);
            f.add(txtName);
            f.add(btn);
            f.add(scroll);
            f.setVisible(true);
        });
    }
}""",
        "pitfalls": ["把 JTextArea 和 JScrollPane 都 add 到容器 → JTextArea 只能有一個父容器，畫面會出錯。", "想累積輸出卻用 `setText()` → 每次都只剩最後一筆。"],
        "exam": [EXAM_NOTE_GUI],
        "quiz": [
            {"q": "需要讓使用者輸入「多行」文字並可捲動，應使用？", "options": ["JLabel", "JTextField", "JTextArea 放進 JScrollPane", "JButton"], "answer": 2, "explain": "JTextArea 支援多行，搭配 JScrollPane 才會出現捲軸。"},
            {"q": "JTextArea 的 `append(\"A\")` 與 `setText(\"A\")` 差異？", "options": ["完全相同", "append 接在原內容後面；setText 取代全部內容", "append 會清空內容", "setText 只能用於 JLabel"], "answer": 1, "explain": "append 累加、setText 取代。"},
        ],
        "mind": ["JLabel 顯示", "JTextField 單行", "JTextArea 多行＋捲軸", "JButton 觸發事件"],
        "terms": [("Component", "元件", "畫面上可見的 UI 物件"), ("JScrollPane", "捲動面板", "為內容提供捲軸的容器")],
        "related": ["gettext-settext"],
    },
    {
        "id": "event-driven",
        "order": 230,
        "category": "gui",
        "title": "事件驅動（Event-Driven）程式設計",
        "en": "Event Handling",
        "keywords": [r"事件", r"(?i)\bevents?\b", r"ActionListener|actionPerformed", r"按一下|點擊"],
        "oneLiner": "GUI 程式先註冊監聽者再等待；使用者一操作就產生事件，EDT 回呼你的 actionPerformed。",
        "plain": "事件驅動像門鈴：程式不是從頭跑到尾就結束，而是先裝好門鈴（註冊監聽者），然後等待；有人按門鈴（事件）時，才執行對應的動作。",
        "pro": [
            "三個角色：**事件來源**（JButton）、**事件物件**（ActionEvent，記錄發生了什麼）、**監聽者**（ActionListener，決定要做什麼）。",
            "`btn.addActionListener(listener)` 是「註冊」；同一個來源可以註冊多個監聽者。",
            "`ActionListener` 只有一個抽象方法 `actionPerformed(ActionEvent e)` → 是**函式介面**，可以用 Lambda：`btn.addActionListener(e -> calculate());`。",
            "所有事件都在 **EDT** 上依序處理：在監聽者中做耗時工作（讀大檔、連網）會讓整個畫面凍結，應改用 `SwingWorker` 或其他執行緒。",
            "講義口訣：**事件驅動 ＝ 操作方式**（什麼時候執行），**物件導向 ＝ 使用的功能／方法**（執行什麼）。",
        ],
        "flow": ["使用者按一下按鈕", "JButton 產生 ActionEvent", "EDT 通知已註冊的監聽者", "執行 actionPerformed()", "更新畫面元件"],
        "codeTitle": "EventDemo.java",
        "code": r"""import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import javax.swing.*;

public class EventDemo {
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            JFrame f = new JFrame("事件驅動示範");
            f.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
            JButton btn = new JButton("按我");
            JLabel lbl = new JLabel("等待按下…");

            // 寫法一：匿名內部類別（WindowBuilder 雙擊按鈕預設產生）
            btn.addActionListener(new ActionListener() {     //# 向事件來源註冊監聽者
                @Override
                public void actionPerformed(ActionEvent e) { //# 按下按鈕時，EDT 回呼這個方法
                    lbl.setText("按下時間：" + java.time.LocalTime.now().withNano(0));
                }
            });

            // 寫法二：Lambda（ActionListener 是函式介面）
            btn.addActionListener(e -> System.out.println("指令：" + e.getActionCommand()));   //# 同一按鈕可註冊多個監聽者

            JPanel p = new JPanel();
            p.add(btn);
            p.add(lbl);
            f.add(p);
            f.pack();
            f.setVisible(true);
        });
    }
}""",
        "pitfalls": ["在 actionPerformed 裡用 `Thread.sleep()` 或跑長迴圈 → 畫面凍結。", "每按一次就再 `addActionListener` 一次 → 監聽者越疊越多，同一動作被執行很多次。"],
        "exam": [EXAM_NOTE_GUI, "函式介面＋Lambda（`e -> ...`）、匿名內部類別存取的區域變數必須是 effectively final —— 這些都是 1Z0-830 考點。"],
        "quiz": [
            {"q": "ActionListener 為何可以用 Lambda 撰寫？", "options": ["因為它是類別", "因為它只有一個抽象方法（函式介面）", "因為它是 static", "因為 Swing 特別支援"], "answer": 1, "explain": "只有一個抽象方法的介面就是函式介面，可以用 Lambda 實作。"},
            {"q": "在 actionPerformed 中執行耗時 10 秒的運算，會發生？", "options": ["沒有影響", "畫面凍結無回應，因為佔用了 EDT", "程式自動改用多執行緒", "編譯錯誤"], "answer": 1, "explain": "EDT 同時負責繪製畫面，被佔用時畫面無法更新。"},
        ],
        "mind": ["來源 → 事件 → 監聽者", "addActionListener 註冊", "Lambda：e -> ...", "別卡住 EDT"],
        "terms": [("Event", "事件", "使用者操作或系統狀態改變的通知"), ("Listener", "監聽者", "收到事件時要執行的處理程式"), ("Functional Interface", "函式介面", "只有一個抽象方法的介面，可用 Lambda 實作")],
        "related": ["windowbuilder", "gettext-settext"],
    },
    {
        "id": "gettext-settext",
        "order": 240,
        "category": "gui",
        "title": "getText() 讀取輸入、setText() 顯示結果",
        "en": "getText() / setText()",
        "keywords": [r"getText|setText", r"(?i)\bparse(Int|Double)\b"],
        "oneLiner": "`getText(): String` 一律回傳字串，計算前要 parse 成數字；`setText(String): void` 取代元件上的文字。",
        "plain": "getText() 是「拿紙條」—— 不管上面寫的是數字還是文字，拿到的永遠是一張字串紙條；要計算就得先翻譯成數字（parseInt）。setText() 是「換一張新紙條貼上去」。",
        "pro": [
            "簽章：`String getText()`、`void setText(String msg)`（定義在 `JTextComponent`；`JLabel`、`JButton` 也有同名方法）。",
            "標準流程：**讀取（getText）→ 清理（trim）→ 轉型（Integer.parseInt／Double.parseDouble）→ 計算 → 顯示（setText）**。",
            "輸入空白或非數字時 `parseInt` 丟出 `NumberFormatException` —— 用 `try-catch` 給使用者友善提示，而不是讓程式崩潰。",
            "數字轉回字串：`setText(\"\" + total)` 或 `setText(String.valueOf(total))`；金額格式可用 `String.format(\"%,d\", total)`。",
        ],
        "flow": ["getText() 取得 String", "trim() 去除空白", "Integer.parseInt 轉成 int", "Model 計算", "setText() 顯示結果"],
        "codeTitle": "PriceFrame.java",
        "code": r"""import javax.swing.*;

public class PriceFrame extends JFrame {
    private final JTextField txtPrice = new JTextField();
    private final JTextField txtQty = new JTextField();
    private final JTextArea txtResult = new JTextArea();

    public PriceFrame() {
        super("小計計算");
        setDefaultCloseOperation(EXIT_ON_CLOSE);
        setLayout(null);
        setSize(320, 240);
        txtPrice.setBounds(20, 20, 120, 25);
        txtQty.setBounds(160, 20, 120, 25);
        JButton btn = new JButton("計算");
        btn.setBounds(20, 55, 260, 28);
        txtResult.setBounds(20, 95, 260, 80);
        add(txtPrice);
        add(txtQty);
        add(btn);
        add(txtResult);
        btn.addActionListener(e -> calculate());
    }

    private void calculate() {
        try {
            int price = Integer.parseInt(txtPrice.getText().trim());   //# getText() 回傳 String，計算前先 parse
            int qty = Integer.parseInt(txtQty.getText().trim());       //# trim() 去掉前後空白
            txtResult.setText("小計：" + price * qty);                  //# setText(String) 取代內容，回傳 void
        } catch (NumberFormatException ex) {                           //# 空白或非數字 → NumberFormatException
            txtResult.setText("請輸入整數！");
        }
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> new PriceFrame().setVisible(true));
    }
}""",
        "pitfalls": ["直接 `txtA.getText() + txtB.getText()` → 字串串接，\"3\" + \"5\" 得到 \"35\" 而不是 8。", "`setText(total)` 傳入 int → 編譯錯誤，參數型別必須是 String。"],
        "exam": [EXAM_NOTE_GUI, "字串與數字的轉換、`+` 運算子在字串串接時由左至右的結合順序（`1 + 2 + \"3\"` 得 `\"33\"`）是考點。"],
        "quiz": [
            {"q": "`Integer.parseInt(txtQty.getText())` 在文字框空白時會？", "options": ["回傳 0", "回傳 null", "丟出 NumberFormatException", "編譯錯誤"], "answer": 2, "explain": "空字串不是合法整數，parseInt 會丟出 NumberFormatException。"},
            {"q": "`setText(String msg)` 的回傳型別是？", "options": ["String", "int", "void", "boolean"], "answer": 2, "explain": "setText 只負責顯示，不回傳任何值。"},
        ],
        "mind": ["getText(): String", "parseInt 轉數字", "try-catch 防呆", "setText(String): void"],
        "terms": [("NumberFormatException", "數字格式例外", "字串無法轉成數字時丟出的例外")],
        "related": ["wrapper-class", "mvc"],
    },
    # ------------------------------------------------------------------ arch
    {
        "id": "mvc",
        "order": 250,
        "category": "arch",
        "title": "MVC 架構：Model／View／Controller",
        "en": "Model–View–Controller",
        "keywords": [r"\bMVC\b", r"(?<![A-Za-z])Model(?![A-Za-z])", r"(?<![A-Za-z])Controller(?![A-Za-z])", r"(?<![A-Za-z])View(?![A-Za-z])"],
        "oneLiner": "Model 管資料與商業邏輯、View 管畫面、Controller 接事件並協調兩者 —— 職責分離，各自修改不互相牽連。",
        "plain": "MVC 像一間餐廳：Model 是廚房（做菜＝商業邏輯），View 是餐桌與菜單（顧客看到的畫面），Controller 是服務生（接單、交給廚房、再把菜端上桌）。換菜單（改畫面）不必重建廚房（改邏輯）。",
        "pro": [
            "**Model（模組化）**：撰寫程式所需的 Class —— 資料欄位與計算規則（例如報價、折扣、運費），完全不依賴任何 Swing 類別，因此可以單獨測試、也能搬到網頁或手機重用。",
            "**View（UI）**：使用者操作畫面 —— JFrame、JTextField、JButton 的排版與顯示，不做商業計算。",
            "**Controller（操作方式）**：例如按一下按鈕（事件）—— 接收事件、用 `getText()` 從 View 讀輸入、呼叫 Model 計算、再用 `setText()` 把結果寫回 View。",
            "好處：**關注點分離**（Separation of Concerns）、容易測試、容易分工（設計師改 View、工程師改 Model）、降低修改的連鎖反應。",
            "延伸：Swing 元件本身就採用變形的 MVC（Separable Model Architecture），例如 `JTextField` 的資料存放在 `Document` 模型中、`JButton` 的狀態存放在 `ButtonModel`。",
        ],
        "flow": ["使用者按下「計算」", "Controller 收到 ActionEvent", "從 View 讀 getText() 並轉型", "呼叫 Model 計算商業邏輯", "Controller 以 setText() 更新 View"],
        "codeTitle": "MvcApp.java",
        "code": r"""import java.awt.GridLayout;
import javax.swing.*;

// ===== M：Model —— 純商業邏輯，完全不知道畫面長怎樣 =====
class QuoteModel {
    int payable(int price, int qty) {            //# Model 可以單獨測試，也能搬到網頁重用
        int subtotal = price * qty;
        int discount = qty >= 100 ? subtotal / 10 : 0;
        return subtotal - discount;
    }
}

// ===== V：View —— 只負責長相，不做計算 =====
class QuoteView extends JFrame {
    final JTextField txtPrice = new JTextField();
    final JTextField txtQty = new JTextField();
    final JButton btnCalc = new JButton("計算應付金額");
    final JLabel lblResult = new JLabel("—");

    QuoteView() {
        super("MVC 報價");
        setDefaultCloseOperation(EXIT_ON_CLOSE);
        setLayout(new GridLayout(3, 2, 6, 6));
        add(new JLabel("單價"));
        add(txtPrice);
        add(new JLabel("數量"));
        add(txtQty);
        add(btnCalc);
        add(lblResult);
        pack();
    }
}

// ===== C：Controller —— 接事件、讀 View、叫 Model、寫回 View =====
class QuoteController {
    QuoteController(QuoteModel model, QuoteView view) {
        view.btnCalc.addActionListener(e -> {   //# ① 使用者按按鈕 → 事件交給 Controller
            try {
                int price = Integer.parseInt(view.txtPrice.getText().trim());   //# ② 從 View 讀輸入（getText）
                int qty = Integer.parseInt(view.txtQty.getText().trim());
                int pay = model.payable(price, qty);                            //# ③ 交給 Model 計算
                view.lblResult.setText("應付 " + pay + " 元");                  //# ④ 結果寫回 View（setText）
            } catch (NumberFormatException ex) {
                view.lblResult.setText("請輸入數字");
            }
        });
    }
}

public class MvcApp {
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            QuoteView view = new QuoteView();
            new QuoteController(new QuoteModel(), view);   //# 在組裝點把三者接起來
            view.setVisible(true);
        });
    }
}""",
        "pitfalls": ["把折扣、運費計算全寫在 actionPerformed 裡 → View 與 Model 糾纏在一起，難以測試與重用。", "Model 裡 import javax.swing 或直接操作 JTextField → 失去 MVC 的意義。"],
        "exam": ["MVC 本身不是 1Z0-830 考題；但「封裝、類別職責、介面與 Lambda」都是 MVC 的實作基礎。"],
        "quiz": [
            {"q": "MVC 中「計算折扣、運費」等商業邏輯應放在？", "options": ["View", "Controller", "Model", "main 方法"], "answer": 2, "explain": "Model 負責資料與商業規則，與畫面無關。"},
            {"q": "MVC 中負責接收按鈕事件、協調 View 與 Model 的是？", "options": ["Model", "View", "Controller", "JVM"], "answer": 2, "explain": "Controller 接收使用者操作，呼叫 Model 並更新 View。"},
        ],
        "mind": ["Model：資料＋邏輯", "View：畫面 UI", "Controller：事件協調", "關注點分離"],
        "terms": [("MVC", "模型-視圖-控制器", "將程式分為資料邏輯、畫面、控制三種職責的架構"), ("Separation of Concerns", "關注點分離", "不同職責放在不同模組，降低耦合")],
        "related": ["event-driven", "encapsulation"],
    },
]


def topic_map():
    return {t["id"]: t for t in TOPICS}
