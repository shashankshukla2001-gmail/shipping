//Seed script for the boxes collection, run by mongosh on first container start.
// - Runs once via the mongo image's /docker-entrypoint-initdb.d hook, only when the data volume is empty
// - Documents must match the Beanie Box model in backend/app/models/boxes_model.py
// - box is a unique string, width/height/length/maxWeight are integers greater than 0
// - Use NumberInt for numeric fields, mongosh stores plain numbers as double by default
/*jshint -W069 */
var seed_boxes = {};

seed_boxes.db_name = process.env.MONGO_INITDB_DATABASE || "shipping"; //Database to seed, set from DB_NAME in docker-compose
seed_boxes.collection = "boxes"; //Collection name, same as Box.Settings.name

seed_boxes.data = [
  { box: "A", width: 150, height: 150, length: 150, maxWeight: 1000 },
  { box: "B", width: 100, height: 200, length: 100, maxWeight: 1000 },
  { box: "C", width: 300, height: 400, length: 300, maxWeight: 3000 },
];

class SeedBoxesHandler {
  constructor(db, db_name, collection) {
    this.db = db;
    this.db_name = db_name;
    this.collection = collection;
    this.BoxesDb = this.db.getSiblingDB(this.db_name);
  }

  init_seed(AllBoxData) {
    /*
    To Initialize boxes collection with default box records
    Parameters
    ----------
    AllBoxData(list): list of box json to be seeded

    */
    this.create_index(); //Unique index on box, same as Beanie creates
    for (var BoxData of AllBoxData) {
      this.upsert_box(BoxData); //Insert or update each box
    }
    this.log_seed_count();
  }

  create_index() {
    /*
    To create unique index on box field
    Matches the index Beanie creates for Indexed(str, unique=True)
    */
    var index_keys = {};
    index_keys["box"] = 1;
    this.BoxesDb[this.collection].createIndex(index_keys, { unique: true });
  }

  upsert_box(BoxData) {
    /*
    To insert box if not present or update existing box
    Upsert on box keeps the script safe to re-run by hand
    Parameters
    ----------
    BoxData(json): {"box":<Name of box>,
                    "width":<Width of box>,
                    "height":<Height of box>,
                    "length":<Length of box>,
                    "maxWeight":<Max weight box can hold>
                   }

    */
    var box_filter = {};
    box_filter["box"] = BoxData["box"];

    var box_update = {
      $set: this.to_box_document(BoxData),
    };

    this.BoxesDb[this.collection].updateOne(box_filter, box_update, {
      upsert: true,
    });
  }

  to_box_document(BoxData) {
    /*
    To convert box json to document matching Box model field types
    Parameters
    ----------
    BoxData(json): Single entry from seed_boxes.data
    Returns
    -------
     : (json)
       Returns box fields with numeric values as NumberInt
    */
    var box_document = {};
    box_document["width"] = NumberInt(BoxData["width"]);
    box_document["height"] = NumberInt(BoxData["height"]);
    box_document["length"] = NumberInt(BoxData["length"]);
    box_document["maxWeight"] = NumberInt(BoxData["maxWeight"]);
    return box_document;
  }

  log_seed_count() {
    /*
    To print count of boxes in collection after seeding
    */
    var box_count = this.BoxesDb[this.collection].countDocuments();
    print(
      `Seeded ${box_count} boxes into ${this.db_name}.${this.collection}`
    );
  }
}

var BoxSeeder = new SeedBoxesHandler(
  db,
  seed_boxes.db_name,
  seed_boxes.collection
);

BoxSeeder.init_seed(seed_boxes.data);
/*jshint +W069 */
